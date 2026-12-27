"""Order preview, confirmation, placement, tracking, reorder, simulator, and realistic cancellation."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.guardrails import (
    HIGH_VALUE_ORDER_THRESHOLD,
    check_restaurant_open,
    enforce_dish_guardrails,
    estimate_eta_minutes,
)
from app.models import CartItem, Dish, Order, OrderConfirmation, OrderItem, Restaurant, User
from app.routers.cart import build_cart_response
from app.schemas import (
    OrderCancelRequest,
    OrderItemResponse,
    OrderPlaceRequest,
    OrderPreviewResponse,
    OrderResponse,
    ReorderResponse,
)
from app.security import get_current_user

router = APIRouter(prefix="/api/orders", tags=["Orders"])

ORDER_LIFECYCLE = [
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]

# Configurable cancellation cutoff window (15 minutes after order creation)
CANCEL_WINDOW_SECONDS = 900


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_cancel_eligibility(order: Order) -> tuple[bool, int]:
    if order.status in {"OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"}:
        return False, 0
    elapsed = (datetime.now(timezone.utc) - _ensure_utc(order.created_at)).total_seconds()
    remaining = max(0, int(CANCEL_WINDOW_SECONDS - elapsed))
    return remaining > 0, remaining


def _serialize_order(db: Session, order: Order) -> OrderResponse:
    restaurant = db.get(Restaurant, order.restaurant_id)
    can_cancel, remaining = _compute_cancel_eligibility(order)
    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        restaurant_id=order.restaurant_id,
        restaurant_name=restaurant.name if restaurant else order.restaurant_id,
        status=order.status,
        total_amount=order.total_amount,
        delivery_address=order.delivery_address,
        estimated_minutes=order.estimated_minutes,
        confirmation_id=order.confirmation_id,
        created_at=_ensure_utc(order.created_at).isoformat(),
        cancelled_at=_ensure_utc(order.cancelled_at).isoformat() if order.cancelled_at else None,
        cancel_reason=order.cancel_reason,
        can_cancel=can_cancel,
        cancel_seconds_remaining=remaining,
        items=[OrderItemResponse.model_validate(i) for i in order.items],
    )


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderPreviewResponse:
    cart = build_cart_response(db, current_user.id)
    if not cart.items or not cart.restaurant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot preview an empty cart.",
        )

    restaurant = db.get(Restaurant, cart.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")

    max_prep = 10
    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        if dish is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dish '{item.dish_id}' not found.")
        enforce_dish_guardrails(current_user, restaurant, dish)
        max_prep = max(max_prep, dish.prep_minutes)

    settings = get_settings()
    eta = estimate_eta_minutes(max_prep, restaurant.lat, restaurant.lng)
    confirmation_id = f"CFM-{uuid.uuid4().hex[:16].upper()}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.confirmation_expire_minutes)
    requires_extra = cart.total_amount > HIGH_VALUE_ORDER_THRESHOLD

    record = OrderConfirmation(
        confirmation_id=confirmation_id,
        user_id=current_user.id,
        restaurant_id=restaurant.id,
        items_snapshot=[i.model_dump() for i in cart.items],
        total_amount=cart.total_amount,
        estimated_minutes=eta,
        requires_extra_confirm=requires_extra,
        used=False,
        expires_at=expires_at,
    )
    db.add(record)
    db.commit()

    return OrderPreviewResponse(
        confirmation_id=confirmation_id,
        restaurant_id=restaurant.id,
        item_count=cart.item_count,
        total_amount=cart.total_amount,
        estimated_minutes=eta,
        expires_at=expires_at.isoformat(),
        requires_extra_confirm=requires_extra,
        items=cart.items,
    )


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def place_order(
    payload: OrderPlaceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    if not payload.confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user confirmation (confirmed=true) is required before placing an order.",
        )

    confirmation = db.get(OrderConfirmation, payload.confirmation_id.strip())
    if confirmation is None or confirmation.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid confirmation_id. Call preview_order first.",
        )
    if confirmation.used:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This confirmation_id has already been used.",
        )
    if _ensure_utc(confirmation.expires_at) < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This confirmation_id has expired. Call preview_order again.",
        )

    restaurant = db.get(Restaurant, confirmation.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")
    check_restaurant_open(restaurant)

    order_id = f"ORD-{uuid.uuid4().hex[:12].upper()}"
    order = Order(
        id=order_id,
        user_id=current_user.id,
        restaurant_id=restaurant.id,
        status="PLACED",
        total_amount=confirmation.total_amount,
        delivery_address=(payload.delivery_address or current_user.address).strip(),
        estimated_minutes=confirmation.estimated_minutes,
        confirmation_id=confirmation.confirmation_id,
    )
    db.add(order)
    db.flush()

    for snap in confirmation.items_snapshot:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=snap["dish_id"],
                dish_name=snap["dish_name"],
                quantity=snap["quantity"],
                unit_price=snap["unit_price"],
            )
        )

    confirmation.used = True
    cart_rows = db.scalars(select(CartItem).where(CartItem.user_id == current_user.id)).all()
    for row in cart_rows:
        db.delete(row)

    db.commit()
    db.refresh(order)
    return _serialize_order(db, order)


@router.get("", response_model=list[OrderResponse])
def order_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[OrderResponse]:
    orders = db.scalars(
        select(Order).where(Order.user_id == current_user.id).order_by(Order.created_at.desc())
    ).all()
    return [_serialize_order(db, o) for o in orders]


@router.get("/{order_id}", response_model=OrderResponse)
def track_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    return _serialize_order(db, order)


@router.post("/{order_id}/advance", response_model=OrderResponse)
def advance_order_status(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order.status == "CANCELLED":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cancelled orders cannot advance.")
    idx = ORDER_LIFECYCLE.index(order.status)
    if idx < len(ORDER_LIFECYCLE) - 1:
        order.status = ORDER_LIFECYCLE[idx + 1]
        db.commit()
        db.refresh(order)
    return _serialize_order(db, order)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: str,
    payload: OrderCancelRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OrderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")
    if order.status == "CANCELLED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This order has already been cancelled.",
        )
    if order.status in {"OUT_FOR_DELIVERY", "DELIVERED"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot cancel an order in status '{order.status}'.",
        )

    can_cancel, _ = _compute_cancel_eligibility(order)
    if not can_cancel:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The 15-minute cancellation window has expired. This order can no longer be cancelled.",
        )

    order.status = "CANCELLED"
    order.cancelled_at = datetime.now(timezone.utc)
    order.cancel_reason = (payload.reason.strip() if payload and payload.reason else "Cancelled by user")
    db.commit()
    db.refresh(order)
    return _serialize_order(db, order)


@router.post("/{order_id}/reorder", response_model=ReorderResponse)
def reorder(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReorderResponse:
    order = db.get(Order, order_id)
    if order is None or order.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found.")

    restaurant = db.get(Restaurant, order.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")
    check_restaurant_open(restaurant)

    # Clear existing cart so reorder starts a clean reviewable cart at current prices
    for existing in db.scalars(select(CartItem).where(CartItem.user_id == current_user.id)).all():
        db.delete(existing)
    db.flush()

    added = 0
    skipped: list[str] = []
    for item in order.items:
        dish = db.get(Dish, item.dish_id)
        if dish is None:
            skipped.append(f"{item.dish_name} (no longer available)")
            continue
        try:
            enforce_dish_guardrails(current_user, restaurant, dish)
        except HTTPException as exc:
            skipped.append(f"{dish.name} ({exc.detail})")
            continue
        db.add(CartItem(user_id=current_user.id, dish_id=dish.id, quantity=item.quantity))
        added += item.quantity

    db.commit()
    cart = build_cart_response(db, current_user.id)
    return ReorderResponse(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        added_count=added,
        skipped_items=skipped,
        cart=cart,
    )
