"""Smart food suggestions based on local time of day and cached city weather."""

from __future__ import annotations

import os
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Dish, Restaurant, User
from app.security import get_current_user

router = APIRouter(prefix="/api/suggestions", tags=["Smart Suggestions"])

_WEATHER_CACHE: dict[str, tuple[float, dict]] = {}
_CACHE_TTL_SECONDS = 900  # 15 minutes


def _time_slot_ist(hour: int | None = None) -> tuple[str, list[str]]:
    if hour is None:
        ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        hour = ist_now.hour
    if 5 <= hour < 12:
        return "morning", ["idli", "dosa", "upma", "paratha", "vada"]
    if 12 <= hour < 16:
        return "afternoon", ["biryani", "thali", "rice", "dal", "paneer"]
    if 16 <= hour < 19:
        return "evening", ["chaat", "puri", "pav", "vada", "dabeli", "brownie"]
    return "night", ["biryani", "paneer", "chicken", "noodles", "dal", "khichdi"]


def _get_cached_weather(city: str) -> dict:
    key = city.strip().lower()
    now = time.time()
    cached = _WEATHER_CACHE.get(key)
    if cached and (now - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    # Optional external weather integration; gracefully falls back when unavailable
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    info = {"available": False, "condition": "unknown", "temp_c": None}
    if api_key:
        try:
            import json
            import urllib.request

            url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&units=metric&appid={api_key}"
            with urllib.request.urlopen(url, timeout=4) as resp:
                data = json.loads(resp.read().decode())
                info = {
                    "available": True,
                    "condition": str(data["weather"][0]["main"]).lower(),
                    "temp_c": round(float(data["main"]["temp"]), 1),
                }
        except Exception:
            pass
    _WEATHER_CACHE[key] = (now, info)
    return info


@router.get("")
def get_smart_suggestions(
    hour_override: int | None = Query(default=None, ge=0, le=23),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    slot, keywords = _time_slot_ist(hour_override)
    weather = _get_cached_weather(current_user.city)
    if weather["available"]:
        if "rain" in weather["condition"]:
            keywords = ["samosa", "pakora", "vada", "soup", "manchurian"] + keywords
        elif weather["temp_c"] is not None and weather["temp_c"] >= 32:
            keywords = ["salad", "custard", "chaat", "rasmalai"] + keywords

    user_allergens = {a.strip().lower() for a in (current_user.allergens or [])}
    stmt = (
        select(Dish, Restaurant)
        .join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(
            func.lower(Restaurant.city) == current_user.city.strip().lower(),
            Restaurant.is_open.is_(True),
        )
        .order_by(Dish.rating.desc(), Dish.id)
    )
    rows = db.execute(stmt).all()

    matched: list[dict] = []
    for dish, rest in rows:
        if current_user.diet == "veg" and dish.veg_type != "veg":
            continue
        if current_user.diet == "jain" and (dish.veg_type != "veg" or not dish.jain_friendly):
            continue
        if current_user.diet == "eggetarian" and dish.veg_type not in {"veg", "egg"}:
            continue
        if user_allergens & {a.strip().lower() for a in (dish.allergens or [])}:
            continue
        name_l = dish.name.lower()
        if any(k in name_l for k in keywords):
            matched.append({
                "id": dish.id,
                "restaurant_id": rest.id,
                "restaurant_name": rest.name,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens or [],
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating,
            })
        if len(matched) >= 6:
            break

    return {
        "city": current_user.city,
        "time_slot": slot,
        "weather": weather,
        "dishes": matched,
    }
