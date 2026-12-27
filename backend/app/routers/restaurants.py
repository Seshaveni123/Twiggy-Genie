from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Dish, Restaurant
from app.schemas import (
    DishResponse,
    PaginatedRestaurantsResponse,
    RestaurantMenuResponse,
    RestaurantResponse,
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("", response_model=PaginatedRestaurantsResponse)
def list_restaurants(
    city: str | None = Query(default=None, description="Filter by city (case-insensitive)"),
    cuisine: str | None = Query(default=None, description="Filter by cuisine (case-insensitive)"),
    min_rating: float | None = Query(default=None, ge=0, le=5, description="Minimum rating"),
    price_band: int | None = Query(default=None, ge=1, le=4, description="Price band (1 to 4)"),
    is_open: bool | None = Query(default=None, description="Filter by open/closed status"),
    limit: int = Query(default=20, ge=1, le=200, description="Max records to return"),
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
    db: Session = Depends(get_db),
) -> PaginatedRestaurantsResponse:
    stmt = select(Restaurant)

    if city:
        stmt = stmt.where(func.lower(Restaurant.city) == city.strip().lower())
    if cuisine:
        stmt = stmt.where(func.lower(Restaurant.cuisine) == cuisine.strip().lower())
    if min_rating is not None:
        stmt = stmt.where(Restaurant.rating >= min_rating)
    if price_band is not None:
        stmt = stmt.where(Restaurant.price_band == price_band)
    if is_open is not None:
        stmt = stmt.where(Restaurant.is_open == is_open)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Restaurant.id).offset(offset).limit(limit)).all()

    return PaginatedRestaurantsResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[RestaurantResponse.model_validate(r) for r in items],
    )


@router.get("/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant(
    restaurant_id: str,
    db: Session = Depends(get_db),
) -> RestaurantResponse:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Restaurant '{restaurant_id}' not found",
        )
    return RestaurantResponse.model_validate(restaurant)


@router.get("/{restaurant_id}/menu", response_model=RestaurantMenuResponse)
def get_restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
) -> RestaurantMenuResponse:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Restaurant '{restaurant_id}' not found",
        )
    dishes = db.scalars(
        select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)
    ).all()
    return RestaurantMenuResponse(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        is_open=restaurant.is_open,
        dish_count=len(dishes),
        dishes=[DishResponse.model_validate(d) for d in dishes],
    )
