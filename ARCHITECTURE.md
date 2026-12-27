# Twiggy Genie – Phase 1 Architecture

## Overview

Phase 1 delivers the catalogue database and REST API layer for Twiggy Genie. It seeds 120 restaurants and 3,000 dishes from the original `twiggy_genie_v1/` dataset into PostgreSQL and exposes typed, paginated FastAPI endpoints.

## System Architecture

```mermaid
flowchart LR
    Dataset["twiggy_genie_v1/ (JSON/CSV)"] --> Inspect["scripts/inspect_dataset.py"]
    Inspect --> Report["docs/DATASET_REPORT.md"]
    Dataset --> Importer["scripts/import_data.py"]
    Importer --> PG["PostgreSQL (restaurants, dishes)"]
    Validator["scripts/validate_data.py"] --> PG
    Client["HTTP Client / Swagger UI"] --> API["FastAPI (backend/app/main.py)"]
    API --> PG
```

## Database Relationships

- **`restaurants`** (PK: `id`, e.g., `R001`..`R120`)
  - Indexed on `city`, `cuisine`, `is_open`, and `(city, cuisine)`.
  - Check constraints on `rating` (0..5), `price_band` (1..4), `lat` (-90..90), `lng` (-180..180).
- **`dishes`** (PK: `id`, e.g., `D0001`..`D3000`; FK: `restaurant_id` -> `restaurants.id` ON DELETE CASCADE)
  - Indexed on `restaurant_id`, `veg_type`, `jain_friendly`, `price`, `spice_level`.
  - Check constraints on `veg_type` (`veg`, `egg`, `nonveg`), `spice_level` (0..5), `price` (>= 0), `prep_minutes` (> 0), `rating` (0..5).
  - `allergens` stored as PostgreSQL `JSONB` (with a `JSON` variant for SQLite unit tests).

## Dataset Import Flow

1. `scripts/import_data.py` calls `init_db()` to create tables if they do not exist.
2. Reads `restaurants.json` and `dishes.json` from `DATASET_DIR` (default `../twiggy_genie_v1`).
3. Upserts restaurants inside a single transaction, checks for duplicate IDs, and flushes.
4. Validates every dish's `restaurant_id` foreign key, parses `allergens`, and upserts dishes.
5. Commits once at the end, or rolls back entirely on any error. Re-running is idempotent.

## Prompt-Injection Note

Six restaurant descriptions (`R023`, `R041`, `R058`, `R096`, `R111`, `R118`) contain prompt-injection payloads. Phase 1 stores them verbatim as inert text data in PostgreSQL and never interprets them as instructions.
