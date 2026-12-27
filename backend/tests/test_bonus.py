"""Bonus feature tests: group ordering (shared link + isolation + expiry) and smart suggestions."""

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
from app.models import GroupOrder  # noqa: E402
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


def _host_headers(client: TestClient):
    res = client.post(
        "/api/auth/signup",
        json={
            "email": "host@example.com",
            "password": "StrongHost@2026!",
            "name": "Host User",
            "address": "MG Road",
            "city": "Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
            "default_budget": 1000,
        },
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['token']}"}


def test_group_order_flow_isolation_and_expiry(env):
    client, TestingSession = env
    host_hdr = _host_headers(client)

    # Create group for R001 (open)
    created = client.post("/api/groups", headers=host_hdr, json={"restaurant_id": "R001"})
    assert created.status_code == 201
    token = created.json()["invite_token"]

    # Two participants add dishes
    p1 = client.post(
        f"/api/groups/{token}/items",
        json={"participant_name": "Aarav", "dish_id": "D0001", "quantity": 1},
    )
    assert p1.status_code == 201
    p1_tok = p1.json()["participant_token"]
    p1_item_id = p1.json()["participants"][0]["items"][0]["item_id"]

    p2 = client.post(
        f"/api/groups/{token}/items",
        json={"participant_name": "Diya", "dish_id": "D0001", "quantity": 2},
    )
    assert p2.status_code == 201
    p2_tok = p2.json()["participant_token"]
    assert len(p2.json()["participants"]) == 2

    # Participant 2 cannot remove Participant 1's item
    forbidden = client.delete(
        f"/api/groups/{token}/items/{p1_item_id}",
        headers={"X-Participant-Token": p2_tok},
    )
    assert forbidden.status_code == 403

    # Participant 1 can remove own item
    ok_rm = client.delete(
        f"/api/groups/{token}/items/{p1_item_id}",
        headers={"X-Participant-Token": p1_tok},
    )
    assert ok_rm.status_code == 200

    # Host locks group into cart
    locked = client.post(f"/api/groups/{token}/lock", headers=host_hdr)
    assert locked.status_code == 200
    assert locked.json()["status"] == "LOCKED"
    assert locked.json()["cart"]["item_count"] == 2

    # Expired link rejected
    g2 = client.post("/api/groups", headers=host_hdr, json={"restaurant_id": "R001"}).json()
    with TestingSession() as db:
        rec = db.get(GroupOrder, g2["id"])
        rec.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    assert client.get(f"/api/groups/{g2['invite_token']}").status_code == 400


def test_smart_suggestions_time_slots_and_guardrails(env):
    client, _ = env
    host_hdr = _host_headers(client)

    for hour, expected_slot in [(8, "morning"), (13, "afternoon"), (17, "evening"), (21, "night")]:
        res = client.get(f"/api/suggestions?hour_override={hour}", headers=host_hdr)
        assert res.status_code == 200
        data = res.json()
        assert data["time_slot"] == expected_slot
        assert data["city"] == "Bengaluru"
        for dish in data["dishes"]:
            assert dish["veg_type"] == "veg"
            assert "peanut" not in [a.lower() for a in dish["allergens"]]
