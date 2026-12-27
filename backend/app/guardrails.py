"""Domain guardrails enforced in code (diet, allergens, closed restaurants, budget)."""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status

from app.models import Dish, Restaurant, User

HIGH_VALUE_ORDER_THRESHOLD = 2000


def is_within_open_hours_ist(open_hours: str | None) -> bool | None:
    """Return True/False from HH:MM-HH:MM in IST (handles overnight), or None if missing/invalid."""
    if not open_hours:
        return None
    parts = open_hours.split("-")
    if len(parts) != 2:
        return None
    s = re.match(r"^(\d{1,2}):(\d{2})$", parts[0].strip())
    e = re.match(r"^(\d{1,2}):(\d{2})$", parts[1].strip())
    if not s or not e:
        return None
    start_min = int(s.group(1)) * 60 + int(s.group(2))
    end_min = int(e.group(1)) * 60 + int(e.group(2))
    ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
    ist_min = ist_now.hour * 60 + ist_now.minute
    if end_min > start_min:
        return start_min <= ist_min < end_min
    return ist_min >= start_min or ist_min < end_min


def check_restaurant_open(restaurant: Restaurant) -> None:
    by_hours = is_within_open_hours_ist(restaurant.open_hours)
    is_open_now = by_hours if by_hours is not None else bool(restaurant.is_open)
    if not is_open_now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This restaurant is currently closed. Please choose another restaurant.",
        )


def check_diet_compatibility(diet: str, dish: Dish) -> None:
    normalized = diet.strip().lower()
    if normalized == "veg" and dish.veg_type != "veg":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dietary violation: dish '{dish.name}' is '{dish.veg_type}', which is not allowed for a 'veg' profile.",
        )
    if normalized == "jain" and (dish.veg_type != "veg" or not dish.jain_friendly):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dietary violation: dish '{dish.name}' is not Jain-friendly.",
        )
    if normalized == "eggetarian" and dish.veg_type not in {"veg", "egg"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dietary violation: dish '{dish.name}' is '{dish.veg_type}', which is not allowed for an 'eggetarian' profile.",
        )


def check_allergens(user_allergens: list[str], dish: Dish) -> None:
    user_set = {a.strip().lower() for a in (user_allergens or []) if a.strip()}
    dish_set = {a.strip().lower() for a in (dish.allergens or []) if a.strip()}
    overlap = sorted(user_set & dish_set)
    if overlap:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Allergen violation: dish '{dish.name}' contains restricted allergen(s): {', '.join(overlap)}.",
        )


def enforce_dish_guardrails(user: User, restaurant: Restaurant, dish: Dish) -> None:
    check_restaurant_open(restaurant)
    check_diet_compatibility(user.diet, dish)
    check_allergens(user.allergens, dish)


def estimate_eta_minutes(
    prep_minutes: int,
    rest_lat: float,
    rest_lng: float,
    user_lat: float | None = None,
    user_lng: float | None = None,
) -> int:
    if user_lat is None or user_lng is None:
        return prep_minutes + 12
    # Haversine distance in km -> ~3 minutes per km (minimum 8 min travel)
    r = 6371.0
    dlat = math.radians(user_lat - rest_lat)
    dlng = math.radians(user_lng - rest_lng)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(rest_lat))
        * math.cos(math.radians(user_lat))
        * math.sin(dlng / 2) ** 2
    )
    km = 2 * r * math.asin(math.sqrt(a))
    travel = max(8, int(round(km * 3)))
    return prep_minutes + travel
