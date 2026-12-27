"""API endpoint tests for restaurants, menus, dishes, pagination, and health."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from scripts.import_data import import_dataset  # noqa: E402


@pytest.fixture(scope="module")
def client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    settings = get_settings()
    with TestingSession() as db:
        import_dataset(db, settings.resolved_dataset_dir)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_root_endpoint(client: TestClient):
    res = client.get("/")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"


def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_list_restaurants_pagination(client: TestClient):
    res = client.get("/api/restaurants?limit=10&offset=0")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] == 120
    assert data["limit"] == 10
    assert data["offset"] == 0
    assert len(data["items"]) == 10


def test_list_restaurants_filters(client: TestClient):
    res = client.get("/api/restaurants?city=Bengaluru&is_open=true&min_rating=3.0&price_band=2")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    for item in data["items"]:
        assert item["city"] == "Bengaluru"
        assert item["is_open"] is True
        assert item["rating"] >= 3.0
        assert item["price_band"] == 2


def test_get_restaurant_detail_and_404(client: TestClient):
    res = client.get("/api/restaurants/R001")
    assert res.status_code == 200
    assert res.json()["id"] == "R001"

    missing = client.get("/api/restaurants/R999")
    assert missing.status_code == 404


def test_get_restaurant_menu(client: TestClient):
    res = client.get("/api/restaurants/R001/menu")
    assert res.status_code == 200
    data = res.json()
    assert data["restaurant_id"] == "R001"
    assert data["dish_count"] == 25
    assert len(data["dishes"]) == 25

    missing = client.get("/api/restaurants/R999/menu")
    assert missing.status_code == 404


def test_list_dishes_filters(client: TestClient):
    res = client.get("/api/dishes?restaurant_id=R001&veg_type=veg&max_price=400")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    for item in data["items"]:
        assert item["restaurant_id"] == "R001"
        assert item["veg_type"] == "veg"
        assert item["price"] <= 400
