"""Idempotent transactional importer for Twiggy Genie restaurants and dishes."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.database import SessionLocal, init_db  # noqa: E402
from app.models import Dish, Restaurant  # noqa: E402


def _parse_allergens(raw: object) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    if isinstance(raw, str):
        return [item.strip() for item in raw.split(";") if item.strip()]
    raise ValueError(f"Unsupported allergens format: {raw!r}")


def import_dataset(db: Session, dataset_dir: Path) -> dict[str, int]:
    restaurants_path = dataset_dir / "restaurants.json"
    dishes_path = dataset_dir / "dishes.json"

    with restaurants_path.open("r", encoding="utf-8") as f:
        restaurants_data = json.load(f)
    with dishes_path.open("r", encoding="utf-8") as f:
        dishes_data = json.load(f)

    summary = {
        "restaurants_inserted": 0,
        "restaurants_updated": 0,
        "dishes_inserted": 0,
        "dishes_updated": 0,
        "errors": 0,
    }

    seen_r_ids: set[str] = set()
    valid_r_ids: set[str] = set()

    for r in restaurants_data:
        rid = str(r["id"]).strip()
        if rid in seen_r_ids:
            raise ValueError(f"Duplicate restaurant ID in dataset: {rid}")
        seen_r_ids.add(rid)
        valid_r_ids.add(rid)

        existing = db.get(Restaurant, rid)
        if existing is None:
            db.add(
                Restaurant(
                    id=rid,
                    name=str(r["name"]).strip(),
                    city=str(r["city"]).strip(),
                    cuisine=str(r["cuisine"]).strip(),
                    description=str(r.get("description", "")),
                    lat=float(r["lat"]),
                    lng=float(r["lng"]),
                    rating=float(r["rating"]),
                    open_hours=str(r["open_hours"]).strip(),
                    is_open=bool(r["is_open"]),
                    price_band=int(r["price_band"]),
                )
            )
            summary["restaurants_inserted"] += 1
        else:
            existing.name = str(r["name"]).strip()
            existing.city = str(r["city"]).strip()
            existing.cuisine = str(r["cuisine"]).strip()
            existing.description = str(r.get("description", ""))
            existing.lat = float(r["lat"])
            existing.lng = float(r["lng"])
            existing.rating = float(r["rating"])
            existing.open_hours = str(r["open_hours"]).strip()
            existing.is_open = bool(r["is_open"])
            existing.price_band = int(r["price_band"])
            summary["restaurants_updated"] += 1

    # Flush restaurants so foreign key checks pass on dishes
    db.flush()

    seen_d_ids: set[str] = set()
    for d in dishes_data:
        did = str(d["id"]).strip()
        rid = str(d["restaurant_id"]).strip()
        if did in seen_d_ids:
            raise ValueError(f"Duplicate dish ID in dataset: {did}")
        seen_d_ids.add(did)
        if rid not in valid_r_ids:
            raise ValueError(f"Dish {did} references unknown restaurant_id: {rid}")

        allergens = _parse_allergens(d.get("allergens"))
        existing = db.get(Dish, did)
        if existing is None:
            db.add(
                Dish(
                    id=did,
                    restaurant_id=rid,
                    name=str(d["name"]).strip(),
                    veg_type=str(d["veg_type"]).strip(),
                    jain_friendly=bool(d["jain_friendly"]),
                    spice_level=int(d["spice_level"]),
                    allergens=allergens,
                    price=int(d["price"]),
                    prep_minutes=int(d["prep_minutes"]),
                    rating=float(d["rating"]),
                )
            )
            summary["dishes_inserted"] += 1
        else:
            existing.restaurant_id = rid
            existing.name = str(d["name"]).strip()
            existing.veg_type = str(d["veg_type"]).strip()
            existing.jain_friendly = bool(d["jain_friendly"])
            existing.spice_level = int(d["spice_level"])
            existing.allergens = allergens
            existing.price = int(d["price"])
            existing.prep_minutes = int(d["prep_minutes"])
            existing.rating = float(d["rating"])
            summary["dishes_updated"] += 1

    db.commit()
    return summary


def main() -> int:
    settings = get_settings()
    init_db()
    with SessionLocal() as db:
        try:
            summary = import_dataset(db, settings.resolved_dataset_dir)
        except Exception as exc:
            db.rollback()
            print(f"IMPORT FAILED (rolled back): {exc}", file=sys.stderr)
            return 1

    print("Import Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
