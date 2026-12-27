"""User-specific shopping cart endpoints with backend guardrail enforcement."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.guardrails import enforce_dish_guardrails
from app.models import CartItem, Dish, Restaurant, User
from app.schemas import CartAddRequest, CartItemDetail, CartResponse, CartUpdateRequest
from app.security import get_current_user

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def build_cart_response(db: Session, user_id: str) -> CartResponse:
    rows = db.scalars(select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.id)).all()
    items: list[CartItemDetail] = []
    total = 0
    rest_id: str | None = None
    for row in rows:
        dish = db.get(Dish, row.dish_id)
        if dish is None:
            continue
        rest_id = dish.restaurant_id
        subtotal = dish.price * row.quantity
        total += subtotal
        items.append(
            CartItemDetail(
                dish_id=dish.id,
                restaurant_id=dish.restaurant_id,
                dish_name=dish.name,
                unit_price=dish.price,
                quantity=row.quantity,
                subtotal=subtotal,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=dish.allergens or [],
            )
        )
    return CartResponse(
        restaurant_id=rest_id,
        item_count=sum(i.quantity for i in items),
        total_amount=total,
        items=items,
    )


@router.get("", response_model=CartResponse)
def view_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    return build_cart_response(db, current_user.id)


@router.post("/items", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
def add_to_cart(
    payload: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    dish = db.get(Dish, payload.dish_id)
    if dish is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Dish '{payload.dish_id}' not found.")
    restaurant = db.get(Restaurant, dish.restaurant_id)
    if restaurant is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found.")

    # Enforce closed-restaurant, diet, and allergen guardrails in code
    enforce_dish_guardrails(current_user, restaurant, dish)

    # Single-restaurant cart rule
    existing_items = db.scalars(select(CartItem).where(CartItem.user_id == current_user.id)).all()
    if existing_items:
        existing_dish = db.get(Dish, existing_items[0].dish_id)
        if existing_dish and existing_dish.restaurant_id != dish.restaurant_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cart can only contain items from one restaurant. Clear your cart first.",
            )

    item = db.scalar(
        select(CartItem).where(CartItem.user_id == current_user.id, CartItem.dish_id == dish.id)
    )
    if item is None:
        db.add(CartItem(user_id=current_user.id, dish_id=dish.id, quantity=payload.quantity))
    else:
        item.quantity += payload.quantity

    db.commit()
    return build_cart_response(db, current_user.id)


@router.patch("/items/{dish_id}", response_model=CartResponse)
def update_cart_item(
    dish_id: str,
    payload: CartUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == current_user.id, CartItem.dish_id == dish_id)
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dish not found in cart.")
    item.quantity = payload.quantity
    db.commit()
    return build_cart_response(db, current_user.id)


@router.delete("/items/{dish_id}", response_model=CartResponse)
def remove_cart_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == current_user.id, CartItem.dish_id == dish_id)
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dish not found in cart.")
    db.delete(item)
    db.commit()
    return build_cart_response(db, current_user.id)


@router.delete("", response_model=CartResponse)
def clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CartResponse:
    rows = db.scalars(select(CartItem).where(CartItem.user_id == current_user.id)).all()
    for row in rows:
        db.delete(row)
    db.commit()
    return build_cart_response(db, current_user.id)
