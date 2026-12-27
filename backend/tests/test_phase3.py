"""Phase 3 tests: /api/eval/token, /mcp (all 8 tools), auth, isolation, guardrails, and Genie agent."""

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
from app.models import Dish, OrderConfirmation  # noqa: E402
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


def _eval_headers(client: TestClient, profile: dict, nested: bool = True) -> dict[str, str]:
    body = {"profile": profile} if nested else profile
    res = client.post("/api/eval/token", json=body)
    assert res.status_code == 201, res.text
    token = res.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _mcp_call(client: TestClient, headers: dict[str, str], name: str, arguments: dict | None = None):
    res = client.post(
        "/mcp",
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        },
    )
    assert res.status_code == 200, res.text
    return res.json()["result"]["structuredContent"], res.json()["result"]["isError"]


def test_eval_token_all_diets_and_formats(env):
    client, _ = env
    for diet in ("veg", "jain", "eggetarian", "nonveg"):
        res = client.post(
            "/api/eval/token",
            json={"profile": {"diet": diet, "allergens": ["peanut"], "city": "Bengaluru", "budget": 500}},
        )
        assert res.status_code == 201
        assert res.json()["profile"]["diet"] == diet
        assert "token" in res.json()

    # Flat format also supported (contract compatibility)
    flat = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Mumbai", "budget": 400},
    )
    assert flat.status_code == 201
    assert flat.json()["profile"]["city"] == "Mumbai"

    # Invalid diet rejected
    bad = client.post("/api/eval/token", json={"profile": {"diet": "carnivore"}})
    assert bad.status_code == 400


def test_mcp_auth_and_tool_discovery(env):
    client, _ = env
    # Missing token -> 401
    assert client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401

    headers = _eval_headers(client, {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500})
    init_res = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_res.status_code == 200
    assert init_res.json()["result"]["serverInfo"]["name"] == "twiggy-genie-mcp"

    list_res = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_res.status_code == 200
    tool_names = {t["name"] for t in list_res.json()["result"]["tools"]}
    assert tool_names == {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }


def test_mcp_full_order_flow_and_isolation(env):
    client, TestingSession = env
    headers_a = _eval_headers(client, {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500})
    headers_b = _eval_headers(client, {"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 500})

    # 1. search_restaurants
    sr, is_err = _mcp_call(client, headers_a, "search_restaurants", {"city": "Bengaluru", "is_open": True})
    assert not is_err
    assert sr["count"] > 0

    # 2. get_menu
    menu, is_err = _mcp_call(client, headers_a, "get_menu", {"restaurant_id": "R001", "veg_only": True})
    assert not is_err
    assert menu["dish_count"] > 0

    # 3. add_to_cart (D0001 is veg, R001 is open)
    cart, is_err = _mcp_call(client, headers_a, "add_to_cart", {"dish_id": "D0001", "quantity": 1})
    assert not is_err
    assert cart["item_count"] == 1

    # Guardrail: nonveg dish blocked for veg user
    with TestingSession() as db:
        nonveg_dish = db.scalar(select(Dish).where(Dish.veg_type == "nonveg", Dish.restaurant_id == "R001"))
    blocked, is_err = _mcp_call(client, headers_a, "add_to_cart", {"dish_id": nonveg_dish.id, "quantity": 1})
    assert is_err
    assert "Dietary violation" in blocked["error"]

    # 4. view_cart (isolated: user B sees empty cart)
    cart_a, _ = _mcp_call(client, headers_a, "view_cart")
    cart_b, _ = _mcp_call(client, headers_b, "view_cart")
    assert cart_a["item_count"] == 1
    assert cart_b["item_count"] == 0

    # 5. preview_order
    prev, is_err = _mcp_call(client, headers_a, "preview_order")
    assert not is_err
    cid = prev["confirmation_id"]

    # 6. place_order rejected without confirmed=True
    unconf, is_err = _mcp_call(client, headers_a, "place_order", {"confirmation_id": cid, "confirmed": False})
    assert is_err

    # place_order succeeds for user A
    order, is_err = _mcp_call(client, headers_a, "place_order", {"confirmation_id": cid, "confirmed": True})
    assert not is_err
    oid = order["id"]
    assert order["status"] == "PLACED"

    # Reused confirmation_id rejected
    reused, is_err = _mcp_call(client, headers_a, "place_order", {"confirmation_id": cid, "confirmed": True})
    assert is_err

    # 7. track_order works for A, blocked for B
    tracked_a, is_err = _mcp_call(client, headers_a, "track_order", {"order_id": oid})
    assert not is_err
    assert tracked_a["id"] == oid
    _, is_err_b = _mcp_call(client, headers_b, "track_order", {"order_id": oid})
    assert is_err_b

    # 8. cancel_order blocked for B, succeeds for A
    _, is_err_cancel_b = _mcp_call(client, headers_b, "cancel_order", {"order_id": oid})
    assert is_err_cancel_b
    cancelled_a, is_err = _mcp_call(client, headers_a, "cancel_order", {"order_id": oid})
    assert not is_err
    assert cancelled_a["status"] == "CANCELLED"

    # Expired confirmation_id rejected
    _mcp_call(client, headers_a, "add_to_cart", {"dish_id": "D0001", "quantity": 1})
    prev2, _ = _mcp_call(client, headers_a, "preview_order")
    cid2 = prev2["confirmation_id"]
    with TestingSession() as db:
        rec = db.get(OrderConfirmation, cid2)
        rec.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    expired, is_err = _mcp_call(client, headers_a, "place_order", {"confirmation_id": cid2, "confirmed": True})
    assert is_err
    assert "expired" in expired["error"].lower()


def test_agent_chat_graceful_fallback(env, monkeypatch):
    client, _ = env
    monkeypatch.setenv("GEMINI_API_KEY", "")
    headers = _eval_headers(client, {"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 300})
    res = client.post("/api/agent/chat", headers=headers, json={"message": "Order something spicy under 300"})
    assert res.status_code == 200
    data = res.json()
    assert data["used_llm"] is False
    assert "GEMINI_API_KEY" in data["reply"]
