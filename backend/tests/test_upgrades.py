"""Upgrade tests: strong passwords, 2-min cancel window, reorder, persistent conversations."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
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
from app.models import Order  # noqa: E402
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


def _signup(client: TestClient, email: str, password: str = "StrongPass@2026!"):
    return client.post(
        "/api/auth/signup",
        json={
            "email": email,
            "password": password,
            "name": "Upgrade Tester",
            "address": "100 Indiranagar, Bengaluru",
            "city": "Bengaluru",
            "diet": "veg",
            "allergens": [],
            "default_budget": 600,
        },
    )


def test_strong_password_policy(env):
    client, _ = env
    assert _signup(client, "weak1@example.com", "short1!A").status_code == 400
    assert _signup(client, "weak2@example.com", "alllowercase123!").status_code == 400
    assert _signup(client, "weak3@example.com", "ALLUPPERCASE123!").status_code == 400
    assert _signup(client, "weak4@example.com", "NoDigitsHere@!").status_code == 400
    assert _signup(client, "weak5@example.com", "NoSpecialChar123").status_code == 400
    assert _signup(client, "ok@example.com", "Twiggy@Genie2026!").status_code == 201


def test_cancellation_window_and_reorder(env):
    client, TestingSession = env
    tok = _signup(client, "orders@example.com").json()["token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    client.post("/api/cart/items", headers=hdr, json={"dish_id": "D0001", "quantity": 1})
    cid = client.post("/api/orders/preview", headers=hdr).json()["confirmation_id"]
    order = client.post("/api/orders", headers=hdr, json={"confirmation_id": cid, "confirmed": True}).json()
    oid = order["id"]
    assert order["can_cancel"] is True
    assert order["cancel_seconds_remaining"] > 0

    # Reorder populates a new cart at current prices
    ro = client.post(f"/api/orders/{oid}/reorder", headers=hdr)
    assert ro.status_code == 200
    assert ro.json()["added_count"] == 1
    assert ro.json()["cart"]["item_count"] == 1

    # Cancel within 2-min window succeeds with reason
    c1 = client.post(f"/api/orders/{oid}/cancel", headers=hdr, json={"reason": "Changed mind"})
    assert c1.status_code == 200
    assert c1.json()["status"] == "CANCELLED"
    assert c1.json()["cancel_reason"] == "Changed mind"

    # Repeated cancel rejected
    c2 = client.post(f"/api/orders/{oid}/cancel", headers=hdr)
    assert c2.status_code == 400

    # Expired 15-min window rejected
    client.post("/api/cart/items", headers=hdr, json={"dish_id": "D0001", "quantity": 1})
    cid2 = client.post("/api/orders/preview", headers=hdr).json()["confirmation_id"]
    oid2 = client.post("/api/orders", headers=hdr, json={"confirmation_id": cid2, "confirmed": True}).json()["id"]
    with TestingSession() as db:
        o = db.get(Order, oid2)
        o.created_at = datetime.now(timezone.utc) - timedelta(minutes=16)
        db.commit()
    exp = client.post(f"/api/orders/{oid2}/cancel", headers=hdr)
    assert exp.status_code == 400
    assert "15-minute" in exp.json()["detail"].lower()


def test_persistent_conversations_crud_and_isolation(env, monkeypatch):
    client, _ = env
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    tok_a = _signup(client, "usera@example.com").json()["token"]
    tok_b = _signup(client, "userb@example.com").json()["token"]
    hdr_a = {"Authorization": f"Bearer {tok_a}"}
    hdr_b = {"Authorization": f"Bearer {tok_b}"}

    # Send message without conversation_id -> auto-creates conversation
    r1 = client.post("/api/agent/chat", headers=hdr_a, json={"message": "Find South Indian food"})
    assert r1.status_code == 200
    conv_id = r1.json()["conversation_id"]
    assert conv_id.startswith("conv-")

    # Continue same conversation
    r2 = client.post("/api/agent/chat", headers=hdr_a, json={"message": "Under 300 rupees", "conversation_id": conv_id})
    assert r2.status_code == 200
    assert r2.json()["conversation_id"] == conv_id

    # Fetch detail -> 4 messages persisted (2 user + 2 assistant)
    detail = client.get(f"/api/agent/conversations/{conv_id}", headers=hdr_a)
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 4

    # Rename
    ren = client.patch(f"/api/agent/conversations/{conv_id}", headers=hdr_a, json={"title": "South Indian Hunt"})
    assert ren.status_code == 200
    assert ren.json()["title"] == "South Indian Hunt"

    # Isolation: user B cannot read/rename/delete user A's conversation
    assert client.get(f"/api/agent/conversations/{conv_id}", headers=hdr_b).status_code == 404
    assert client.delete(f"/api/agent/conversations/{conv_id}", headers=hdr_b).status_code == 404

    # Delete
    assert client.delete(f"/api/agent/conversations/{conv_id}", headers=hdr_a).status_code == 200
    assert client.get(f"/api/agent/conversations/{conv_id}", headers=hdr_a).status_code == 404
