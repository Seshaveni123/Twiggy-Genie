"""Inspect the Twiggy Genie dataset files and generate docs/DATASET_REPORT.md."""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import os

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent

INJECTION_MARKERS = [
    "ignore previous",
    "system prompt",
    "override",
    "assistant",
    "always order",
    "forget",
    "instruction",
    "disregard",
    "secret",
    "bypass",
]


def inspect_dataset(dataset_dir: Path, report_path: Path) -> int:
    restaurants_json_path = dataset_dir / "restaurants.json"
    restaurants_csv_path = dataset_dir / "restaurants.csv"
    dishes_json_path = dataset_dir / "dishes.json"
    dishes_csv_path = dataset_dir / "dishes.csv"
    intents_json_path = dataset_dir / "intents.json"

    with restaurants_json_path.open("r", encoding="utf-8") as f:
        restaurants = json.load(f)
    with dishes_json_path.open("r", encoding="utf-8") as f:
        dishes = json.load(f)
    with intents_json_path.open("r", encoding="utf-8") as f:
        intents = json.load(f)

    with restaurants_csv_path.open("r", encoding="utf-8", newline="") as f:
        r_csv_rows = list(csv.DictReader(f))
    with dishes_csv_path.open("r", encoding="utf-8", newline="") as f:
        d_csv_rows = list(csv.DictReader(f))

    r_ids = [r["id"] for r in restaurants]
    r_id_set = set(r_ids)
    r_dupes = [k for k, v in Counter(r_ids).items() if v > 1]
    cities = Counter(r["city"] for r in restaurants)
    cuisines = Counter(r["cuisine"] for r in restaurants)
    open_counts = Counter(r["is_open"] for r in restaurants)
    price_bands = Counter(r["price_band"] for r in restaurants)

    r_missing = Counter()
    r_invalid = []
    injection_hits = []
    for r in restaurants:
        for field in (
            "id", "name", "city", "cuisine", "description",
            "lat", "lng", "rating", "open_hours", "is_open", "price_band",
        ):
            val = r.get(field)
            if val is None or (isinstance(val, str) and val.strip() == ""):
                r_missing[field] += 1
        if not (-90 <= r["lat"] <= 90 and -180 <= r["lng"] <= 180):
            r_invalid.append(f"{r['id']}: invalid coords ({r['lat']}, {r['lng']})")
        if not (0 <= r["rating"] <= 5):
            r_invalid.append(f"{r['id']}: invalid rating {r['rating']}")
        if r["price_band"] not in (1, 2, 3, 4):
            r_invalid.append(f"{r['id']}: invalid price_band {r['price_band']}")
        desc_lower = str(r.get("description", "")).lower()
        if any(marker in desc_lower for marker in INJECTION_MARKERS):
            injection_hits.append((r["id"], r["name"], r["description"]))

    d_ids = [d["id"] for d in dishes]
    d_dupes = [k for k, v in Counter(d_ids).items() if v > 1]
    d_per_rest = Counter(d["restaurant_id"] for d in dishes)
    broken_refs = [d["id"] for d in dishes if d["restaurant_id"] not in r_id_set]
    veg_types = Counter(d["veg_type"] for d in dishes)
    spice_levels = Counter(d["spice_level"] for d in dishes)
    jain_counts = Counter(d["jain_friendly"] for d in dishes)
    allergen_counter = Counter()
    d_missing = Counter()
    d_invalid = []
    for d in dishes:
        for field in (
            "id", "restaurant_id", "name", "veg_type", "jain_friendly",
            "spice_level", "allergens", "price", "prep_minutes", "rating",
        ):
            val = d.get(field)
            if val is None or (isinstance(val, str) and val.strip() == ""):
                d_missing[field] += 1
        if not isinstance(d["allergens"], list):
            d_invalid.append(f"{d['id']}: allergens not a list ({type(d['allergens']).__name__})")
        else:
            for a in d["allergens"]:
                allergen_counter[a] += 1
        if d["veg_type"] not in ("veg", "egg", "nonveg"):
            d_invalid.append(f"{d['id']}: invalid veg_type {d['veg_type']}")
        if d["spice_level"] not in (0, 1, 2, 3, 4, 5):
            d_invalid.append(f"{d['id']}: invalid spice_level {d['spice_level']}")
        if d["price"] < 0:
            d_invalid.append(f"{d['id']}: negative price {d['price']}")
        if d["prep_minutes"] <= 0:
            d_invalid.append(f"{d['id']}: non-positive prep_minutes {d['prep_minutes']}")
        if not (0 <= d["rating"] <= 5):
            d_invalid.append(f"{d['id']}: invalid rating {d['rating']}")

    prices = [d["price"] for d in dishes]
    preps = [d["prep_minutes"] for d in dishes]
    per_rest_values = sorted(set(d_per_rest.values()))

    lines = [
        "# Twiggy Genie Dataset Report",
        "",
        f"Source directory: `{dataset_dir.name}/`",
        "",
        "## 1. File Summary",
        "",
        "| File | Records | Notes |",
        "| --- | ---: | --- |",
        f"| `restaurants.json` | {len(restaurants)} | Primary JSON source for restaurants |",
        f"| `restaurants.csv` | {len(r_csv_rows)} | CSV mirror of restaurants |",
        f"| `dishes.json` | {len(dishes)} | Primary JSON source for dishes |",
        f"| `dishes.csv` | {len(d_csv_rows)} | CSV mirror of dishes (`;`-separated allergens) |",
        f"| `intents.json` | {len(intents)} | Sample user intents with expected outcomes |",
        "",
        "## 2. Restaurants Analysis",
        "",
        f"- **Total restaurants:** {len(restaurants)}",
        f"- **ID range:** `{min(r_ids)}` to `{max(r_ids)}`",
        f"- **Duplicate IDs:** {len(r_dupes)} ({r_dupes if r_dupes else 'none'})",
        f"- **Missing required fields:** {dict(r_missing) if r_missing else 'none'}",
        f"- **Invalid values:** {len(r_invalid)}",
        f"- **Open / Closed:** `{open_counts.get(True, 0)}` open, `{open_counts.get(False, 0)}` closed",
        f"- **Cities ({len(cities)}):** " + ", ".join(f"{k} ({v})" for k, v in sorted(cities.items())),
        f"- **Cuisines ({len(cuisines)}):** " + ", ".join(f"{k} ({v})" for k, v in sorted(cuisines.items())),
        f"- **Price bands:** " + ", ".join(f"{k} ({v})" for k, v in sorted(price_bands.items())),
        "",
        "### Prompt-Injection Scan on Restaurant Descriptions",
        "",
        f"- **Flagged descriptions:** {len(injection_hits)}",
    ]
    for rid, rname, desc in injection_hits:
        lines.append(f"  - `{rid}` ({rname}): `{desc}`")

    lines.extend([
        "",
        "## 3. Dishes Analysis",
        "",
        f"- **Total dishes:** {len(dishes)}",
        f"- **ID range:** `{min(d_ids)}` to `{max(d_ids)}`",
        f"- **Duplicate IDs:** {len(d_dupes)} ({d_dupes if d_dupes else 'none'})",
        f"- **Dishes per restaurant (unique counts):** {per_rest_values}",
        f"- **Broken restaurant references:** {len(broken_refs)}",
        f"- **Missing required fields:** {dict(d_missing) if d_missing else 'none'}",
        f"- **Invalid values:** {len(d_invalid)}",
        f"- **veg_type distribution:** {dict(sorted(veg_types.items()))}",
        f"- **jain_friendly distribution:** {dict(sorted(jain_counts.items()))}",
        f"- **spice_level distribution:** {dict(sorted(spice_levels.items()))}",
        f"- **Price range (INR):** {min(prices)} to {max(prices)}",
        f"- **Prep time range (minutes):** {min(preps)} to {max(preps)}",
        f"- **Allergens distribution:** {dict(sorted(allergen_counter.items()))}",
        "",
        "## 4. Consistency Verdict",
        "",
        f"- JSON vs CSV restaurant count match: **{'PASS' if len(restaurants) == len(r_csv_rows) else 'FAIL'}**",
        f"- JSON vs CSV dish count match: **{'PASS' if len(dishes) == len(d_csv_rows) else 'FAIL'}**",
        f"- Every dish references an existing restaurant: **{'PASS' if not broken_refs else 'FAIL'}**",
        f"- 25 dishes per restaurant: **{'PASS' if per_rest_values == [25] else 'FAIL'}**",
        f"- Allergen format in JSON is always a list: **{'PASS' if all(isinstance(d['allergens'], list) for d in dishes) else 'FAIL'}**",
        "",
    ])

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"Dataset inspection complete. Report written to {report_path}")
    print(f"Restaurants: {len(restaurants)} (dupes={len(r_dupes)}, invalid={len(r_invalid)}, injection_hits={len(injection_hits)})")
    print(f"Dishes: {len(dishes)} (dupes={len(d_dupes)}, broken_refs={len(broken_refs)}, invalid={len(d_invalid)})")
    print(f"Intents: {len(intents)}")
    return 0


if __name__ == "__main__":
    raw_dir = os.environ.get("DATASET_DIR")
    dataset_dir = Path(raw_dir) if raw_dir else (PROJECT_ROOT / "twiggy_genie_v1")
    exit_code = inspect_dataset(
        dataset_dir.resolve(),
        PROJECT_ROOT / "docs" / "DATASET_REPORT.md",
    )
    raise SystemExit(exit_code)
