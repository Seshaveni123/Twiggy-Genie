"""Group ordering with secure, expiring shared invite links and participant isolation."""

from __future__ import annotations

import secrets
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.guardrails import check_restaurant_open, enforce_dish_guardrails
from app.models import CartItem, Dish, GroupOrder, GroupOrderItem, Restaurant, User
from app.routers.cart import build_cart_response
from app.security import get_current_user

router = APIRouter(prefix="/api/groups", tags=["Group Orders"])

GROUP_TTL_HOURS = 4


class CreateGroupRequest(BaseModel):
    restaurant_id: str


class GroupAddItemRequest(BaseModel):
    participant_name: str = Field(..., min_length=1, max_length=100)
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=20)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_valid_group(db: Session, invite_token: str) -> GroupOrder:
    group = db.scalar(select(GroupOrder).where(GroupOrder.invite_token == invite_token))
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group order not found.")
    if _ensure_utc(group.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This group invitation link has expired.")
    return group


def _serialize_group(db: Session, group: GroupOrder) -> dict:
    restaurant = db.get(Restaurant, group.restaurant_id)
    by_participant: dict[str, list[dict]] = defaultdict(list)
    total = 0
    for row in group.items:
        dish = db.get(Dish, row.dish_id)
        if dish is None:
            continue
        subtotal = dish.price * row.quantity
        total += subtotal
        by_participant[row.participant_name].append({
            "item_id": row.id,
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": row.quantity,
            "unit_price": dish.price,
            "subtotal": subtotal,
        })

    participants = [
        {
            "name": name,
            "subtotal": sum(i["subtotal"] for i in items),
            "items": items,
        }
        for name, items in by_participant.items()
    ]
    return {
        "id": group.id,
        "invite_token": group.invite_token,
        "restaurant_id": group.restaurant_id,
        "restaurant_name": restaurant.name if restaurant else group.restaurant_id,
        "is_open": restaurant.is_open if restaurant else False,
        "status": group.status,
        "expires_at": _ensure_utc(group.expires_at).isoformat(),
        "total_amount": total,
        "participants": participants,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_group_order(
    payload: CreateGroupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    restaurant = db.get(Restaurant, payload.restaurant_id.strip())
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")
    check_restaurant_open(restaurant)

    now = datetime.now(timezone.utc)
    group = GroupOrder(
        id=f"grp-{uuid.uuid4().hex[:12]}",
        invite_token=secrets.token_urlsafe(18),
        host_user_id=current_user.id,
        restaurant_id=restaurant.id,
        status="OPEN",
        expires_at=now + timedelta(hours=GROUP_TTL_HOURS),
        created_at=now,
    )
    db.add(group)
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group)


@router.get("/{invite_token}")
def get_group_order(invite_token: str, db: Session = Depends(get_db)) -> dict:
    group = _get_valid_group(db, invite_token)
    return _serialize_group(db, group)


@router.post("/{invite_token}/items", status_code=status.HTTP_201_CREATED)
def add_group_item(
    invite_token: str,
    payload: GroupAddItemRequest,
    x_participant_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    group = _get_valid_group(db, invite_token)
    if group.status != "OPEN":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This group order is locked.")
    restaurant = db.get(Restaurant, group.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")
    check_restaurant_open(restaurant)

    dish = db.get(Dish, payload.dish_id.strip())
    if dish is None or dish.restaurant_id != group.restaurant_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dish does not belong to this group's restaurant.")

    ptoken = x_participant_token or secrets.token_urlsafe(16)
    db.add(
        GroupOrderItem(
            group_id=group.id,
            participant_name=payload.participant_name.strip(),
            participant_token=ptoken,
            dish_id=dish.id,
            quantity=payload.quantity,
        )
    )
    db.commit()
    db.refresh(group)
    data = _serialize_group(db, group)
    data["participant_token"] = ptoken
    return data


@router.delete("/{invite_token}/items/{item_id}")
def remove_group_item(
    invite_token: str,
    item_id: int,
    x_participant_token: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> dict:
    group = _get_valid_group(db, invite_token)
    if group.status != "OPEN":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This group order is locked.")
    item = db.get(GroupOrderItem, item_id)
    if item is None or item.group_id != group.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group item not found.")
    if not x_participant_token or x_participant_token != item.participant_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only remove your own items.")
    db.delete(item)
    db.commit()
    db.refresh(group)
    return _serialize_group(db, group)


@router.post("/{invite_token}/lock")
def lock_group_to_host_cart(
    invite_token: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """Host locks the group order and moves eligible items into their cart for preview & explicit confirmation."""
    group = _get_valid_group(db, invite_token)
    if group.host_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the group host can lock this order.")
    restaurant = db.get(Restaurant, group.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")
    check_restaurant_open(restaurant)

    # Clear host cart before importing combined group items
    for old in db.scalars(select(CartItem).where(CartItem.user_id == current_user.id)).all():
        db.delete(old)
    db.flush()

    skipped: list[str] = []
    merged: dict[str, int] = defaultdict(int)
    for row in group.items:
        dish = db.get(Dish, row.dish_id)
        if dish is None:
            skipped.append(f"Dish {row.dish_id} unavailable")
            continue
        try:
            enforce_dish_guardrails(current_user, restaurant, dish)
        except HTTPException as exc:
            skipped.append(f"{dish.name} ({exc.detail})")
            continue
        merged[dish.id] += row.quantity

    for dish_id, qty in merged.items():
        db.add(CartItem(user_id=current_user.id, dish_id=dish_id, quantity=qty))

    group.status = "LOCKED"
    db.commit()
    return {
        "status": "LOCKED",
        "skipped_items": skipped,
        "cart": build_cart_response(db, current_user.id).model_dump(),
    }
