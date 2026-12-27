from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Dish
from app.schemas import DishResponse, PaginatedDishesResponse

router = APIRouter(prefix="/api/dishes", tags=["Dishes"])


@router.get("", response_model=PaginatedDishesResponse)
def list_dishes(
    restaurant_id: str | None = Query(default=None, description="Filter by restaurant ID"),
    veg_type: str | None = Query(
        default=None,
        pattern="^(veg|egg|nonveg)$",
        description="Filter by veg_type (veg, egg, nonveg)",
    ),
    jain_friendly: bool | None = Query(default=None, description="Filter by Jain-friendly status"),
    max_price: int | None = Query(default=None, ge=0, description="Maximum dish price in rupees"),
    spice_level: int | None = Query(default=None, ge=0, le=5, description="Exact spice level (0 to 5)"),
    limit: int = Query(default=20, ge=1, le=200, description="Max records to return"),
    offset: int = Query(default=0, ge=0, description="Number of records to skip"),
    db: Session = Depends(get_db),
) -> PaginatedDishesResponse:
    stmt = select(Dish)

    if restaurant_id:
        stmt = stmt.where(Dish.restaurant_id == restaurant_id.strip())
    if veg_type:
        stmt = stmt.where(Dish.veg_type == veg_type)
    if jain_friendly is not None:
        stmt = stmt.where(Dish.jain_friendly == jain_friendly)
    if max_price is not None:
        stmt = stmt.where(Dish.price <= max_price)
    if spice_level is not None:
        stmt = stmt.where(Dish.spice_level == spice_level)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    items = db.scalars(stmt.order_by(Dish.id).offset(offset).limit(limit)).all()

    return PaginatedDishesResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[DishResponse.model_validate(d) for d in items],
    )
