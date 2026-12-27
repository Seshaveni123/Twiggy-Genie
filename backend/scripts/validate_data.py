"""Validate imported Twiggy Genie data in the database with PASS/FAIL checks."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal  # noqa: E402
from app.models import Dish, Restaurant  # noqa: E402


def validate_database(db: Session) -> bool:
    restaurants = db.scalars(select(Restaurant)).all()
    dishes = db.scalars(select(Dish)).all()

    r_ids = {r.id for r in restaurants}
    d_ids = {d.id for d in dishes}
    cities = {r.city for r in restaurants}
    per_rest = Counter(d.restaurant_id for d in dishes)

    checks = [
        ("Restaurant count == 120", len(restaurants) == 120, f"got {len(restaurants)}"),
        ("Dish count == 3000", len(dishes) == 3000, f"got {len(dishes)}"),
        ("Unique restaurant IDs", len(r_ids) == len(restaurants), f"{len(r_ids)} unique"),
        ("Unique dish IDs", len(d_ids) == len(dishes), f"{len(d_ids)} unique"),
        (
            "25 dishes per restaurant",
            len(per_rest) == len(restaurants) and set(per_rest.values()) == {25},
            f"counts={sorted(set(per_rest.values()))}",
        ),
        ("6 cities present", len(cities) == 6, f"cities={sorted(cities)}"),
        (
            "All dish restaurant_id valid",
            all(d.restaurant_id in r_ids for d in dishes),
            "checked all foreign keys",
        ),
        (
            "All veg_type in {veg, egg, nonveg}",
            all(d.veg_type in {"veg", "egg", "nonveg"} for d in dishes),
            "checked all dishes",
        ),
        (
            "All spice_level in 0..5",
            all(0 <= d.spice_level <= 5 for d in dishes),
            "checked all dishes",
        ),
        (
            "All prices >= 0",
            all(d.price >= 0 for d in dishes),
            "checked all dishes",
        ),
        (
            "All restaurant coordinates valid",
            all(-90 <= r.lat <= 90 and -180 <= r.lng <= 180 for r in restaurants),
            "checked all restaurants",
        ),
        (
            "All allergens stored as list of strings",
            all(isinstance(d.allergens, list) and all(isinstance(a, str) for a in d.allergens) for d in dishes),
            "checked all dishes",
        ),
    ]

    all_ok = True
    for name, passed, detail in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_ok = False
        print(f"[{status}] {name} ({detail})")
    return all_ok


def main() -> int:
    with SessionLocal() as db:
        try:
            ok = validate_database(db)
        except Exception as exc:
            print(f"[FAIL] Validation error: {exc}", file=sys.stderr)
            return 1
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
