"""Database connectivity, import idempotency, and schema constraint tests."""

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.database import Base, check_db_connection  # noqa: E402
from app.models import Dish, Restaurant  # noqa: E402
from scripts.import_data import import_dataset  # noqa: E402
from scripts.validate_data import validate_database  # noqa: E402


def _make_test_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    return Session()


def test_db_connectivity():
    db = _make_test_session()
    try:
        ok, err = check_db_connection(db)
        assert ok is True
        assert err is None
    finally:
        db.close()


def test_import_and_validate_dataset_idempotent():
    settings = get_settings()
    db = _make_test_session()
    try:
        first = import_dataset(db, settings.resolved_dataset_dir)
        assert first["restaurants_inserted"] == 120
        assert first["dishes_inserted"] == 3000

        # Running a second time must not duplicate records
        second = import_dataset(db, settings.resolved_dataset_dir)
        assert second["restaurants_inserted"] == 0
        assert second["dishes_inserted"] == 0
        assert second["restaurants_updated"] == 120
        assert second["dishes_updated"] == 3000

        assert validate_database(db) is True

        r001 = db.get(Restaurant, "R001")
        assert r001 is not None
        d0001 = db.get(Dish, "D0001")
        assert d0001 is not None
        assert d0001.restaurant_id == "R001"
        assert len(db.scalars(select(Restaurant)).all()) == 120
        assert len(db.scalars(select(Dish)).all()) == 3000
    finally:
        db.close()
