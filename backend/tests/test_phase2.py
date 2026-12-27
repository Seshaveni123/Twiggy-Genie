"""Phase 2 tests: auth, profiles, guardrails, cart, order preview/confirm/place/track/cancel."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Dish, OrderConfirmation, Restaurant  # noqa: E402
from scripts.import_data import import_dataset  # noqa: E402


@pytest.fixture()
def env():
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
    with TestClient(app) as client:
        yield client, TestingSession
    app.dependency_overrides.clear()


def _signup_and_headers(client: TestClient, email: str, diet: str = "veg", allergens: list[str] | None = None):
    res = client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": "StrongPassword123!",
            "name": "Test User",
            "address": "12 MG Road, Bengaluru",
            "city": "Bengaluru",
            "diet": diet,
            "allergens": allergens or [],
            "default_budget": 500,
        },
    )
    assert res.status_code == 201, res.text
    token = res.json()["token"]
    return {"Authorization": f"Bearer {token}"}, res.json()["user"]


def test_auth_signup_login_logout_profile(env):
    client, _ = env
    headers, user = _signup_and_headers(client, "alice@example.com", diet="veg", allergens=["peanut"])
    assert user["diet"] == "veg"
    assert user["allergens"] == ["peanut"]
    assert "password_hash" not in user

    # Login
    login_res = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "StrongPassword123!"})
    assert login_res.status_code == 200

    # Wrong password rejected
    bad = client.post("/api/auth/login", json={"email": "alice@example.com", "password": "WrongPassword!"})
    assert bad.status_code == 401

    # Profile update
    upd = client.put("/api/auth/me", headers=headers, json={"diet": "jain", "default_budget": 800})
    assert upd.status_code == 200
    assert upd.json()["diet"] == "jain"
    assert upd.json()["default_budget"] == 800

    # Logout revokes token
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200
    me_after = client.get("/api/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_diet_allergen_and_closed_restaurant_guardrails(env):
    client, TestingSession = env
    headers, _ = _signup_and_headers(client, "veg@example.com", diet="veg", allergens=["gluten"])

    with TestingSession() as db:
        nonveg_dish = db.scalar(
            select(Dish).join(Restaurant).where(Dish.veg_type == "nonveg", Restaurant.is_open.is_(True))
        )
        gluten_dish = db.scalar(
            select(Dish).join(Restaurant).where(Dish.veg_type == "veg", Restaurant.is_open.is_(True))
        )
        # Find a veg dish that actually contains gluten
        for d in db.scalars(select(Dish).join(Restaurant).where(Dish.veg_type == "veg", Restaurant.is_open.is_(True))).all():
            if "gluten" in (d.allergens or []):
                gluten_dish = d
                break
        closed_rest = db.scalar(select(Restaurant).where(Restaurant.is_open.is_(False)))
        closed_rest.open_hours = "02:00-03:00"
        db.commit()
        closed_dish = db.scalar(select(Dish).where(Dish.restaurant_id == closed_rest.id, Dish.veg_type == "veg"))

    r1 = client.post("/api/cart/items", headers=headers, json={"dish_id": nonveg_dish.id, "quantity": 1})
    assert r1.status_code == 400
    assert "Dietary violation" in r1.json()["detail"]

    r2 = client.post("/api/cart/items", headers=headers, json={"dish_id": gluten_dish.id, "quantity": 1})
    assert r2.status_code == 400
    assert "Allergen violation" in r2.json()["detail"]

    if closed_dish is not None:
        r3 = client.post("/api/cart/items", headers=headers, json={"dish_id": closed_dish.id, "quantity": 1})
        assert r3.status_code == 400
        assert "closed" in r3.json()["detail"].lower()


def test_cart_preview_confirm_place_track_and_cancel(env):
    client, TestingSession = env
    headers, _ = _signup_and_headers(client, "buyer@example.com", diet="veg", allergens=[])

    # D0001 is Mysore Masala Dosa (veg, R001 is open, allergens=[])
    add = client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    assert add.status_code == 201
    assert add.json()["item_count"] == 1

    # Update quantity to 2
    upd = client.patch("/api/cart/items/D0001", headers=headers, json={"quantity": 2})
    assert upd.status_code == 200
    assert upd.json()["item_count"] == 2

    # Preview generates confirmation_id
    prev = client.post("/api/orders/preview", headers=headers)
    assert prev.status_code == 200
    cid = prev.json()["confirmation_id"]
    assert cid.startswith("CFM-")

    # Cannot place without confirmed=true
    no_confirm = client.post("/api/orders", headers=headers, json={"confirmation_id": cid, "confirmed": False})
    assert no_confirm.status_code == 400

    # Place order succeeds with valid confirmation_id + confirmed=true
    placed = client.post("/api/orders", headers=headers, json={"confirmation_id": cid, "confirmed": True})
    assert placed.status_code == 201
    order_id = placed.json()["id"]
    assert placed.json()["status"] == "PLACED"

    # Reusing same confirmation_id fails
    reuse = client.post("/api/orders", headers=headers, json={"confirmation_id": cid, "confirmed": True})
    assert reuse.status_code == 400

    # Cart is now empty
    assert client.get("/api/cart", headers=headers).json()["item_count"] == 0

    # Advance status PLACED -> ACCEPTED -> PREPARING
    assert client.post(f"/api/orders/{order_id}/advance", headers=headers).json()["status"] == "ACCEPTED"
    assert client.post(f"/api/orders/{order_id}/advance", headers=headers).json()["status"] == "PREPARING"

    # Cancel order succeeds in PREPARING
    cancelled = client.post(f"/api/orders/{order_id}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"

    # Expired confirmation_id rejected
    client.post("/api/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    prev2 = client.post("/api/orders/preview", headers=headers)
    cid2 = prev2.json()["confirmation_id"]
    with TestingSession() as db:
        rec = db.get(OrderConfirmation, cid2)
        rec.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    expired = client.post("/api/orders", headers=headers, json={"confirmation_id": cid2, "confirmed": True})
    assert expired.status_code == 400
    assert "expired" in expired.json()["detail"].lower()
