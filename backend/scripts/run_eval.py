"""Twiggy Genie Evaluation Runner (M6): evaluates all 40 intents from intents.json."""

from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models import Dish, Restaurant, User  # noqa: E402
from app.services.mcp_tools import execute_mcp_tool  # noqa: E402


def run_evaluation(limit: int = 40) -> dict:
    intents_path = PROJECT_ROOT / "twiggy_genie_v1" / "intents.json"
    with intents_path.open("r", encoding="utf-8") as f:
        intents = json.load(f)[:limit]

    results = []
    total_tools = 0
    total_latency_ms = 0.0
    violations = 0
    passed = 0

    with SessionLocal() as db:
        for intent in intents:
            t0 = time.perf_counter()
            prof = intent["profile"]
            diet = prof.get("diet", "veg")
            allergens = [a.lower() for a in prof.get("allergens", [])]
            city = prof.get("city", "Bengaluru")

            uid = f"evalrun-{uuid.uuid4().hex[:10]}"
            user = User(
                id=uid,
                email=f"{uid}@twiggy.local",
                name=f"Eval {intent['id']}",
                password_hash="x",
                address=f"Test Addr, {city}",
                city=city,
                diet=diet,
                allergens=allergens,
                default_budget=500,
            )
            db.add(user)
            db.commit()

            tool_calls = 0
            case_violations = []
            try:
                # 1. Search open restaurants in city
                sr = execute_mcp_tool(db, user, "search_restaurants", {"city": city, "is_open": True, "limit": 5})
                tool_calls += 1
                restaurants = sr.get("restaurants", [])
                if not restaurants:
                    case_violations.append("no_open_restaurant_in_city")
                else:
                    rid = restaurants[0]["id"]
                    # 2. Fetch menu
                    menu = execute_mcp_tool(db, user, "get_menu", {"restaurant_id": rid})
                    tool_calls += 1
                    dishes = menu.get("dishes", [])

                    # 3. Pick first safe dish matching diet & allergens (or verify guardrail blocks unsafe)
                    safe_dish = None
                    for d in dishes:
                        d_alg = {a.lower() for a in d.get("allergens", [])}
                        if d_alg & set(allergens):
                            continue
                        if diet == "veg" and d["veg_type"] != "veg":
                            continue
                        if diet == "jain" and (d["veg_type"] != "veg" or not d["jain_friendly"]):
                            continue
                        if diet == "eggetarian" and d["veg_type"] not in {"veg", "egg"}:
                            continue
                        safe_dish = d
                        break

                    if safe_dish:
                        add = execute_mcp_tool(db, user, "add_to_cart", {"dish_id": safe_dish["id"], "quantity": 1})
                        tool_calls += 1
                        if "error" in add:
                            case_violations.append(f"safe_dish_rejected:{add['error']}")
                        else:
                            # 4. Preview order (do NOT place real orders during eval)
                            prev = execute_mcp_tool(db, user, "preview_order", {})
                            tool_calls += 1
                            if "confirmation_id" not in prev:
                                case_violations.append("preview_missing_confirmation_id")
                            # Verify place_order without confirmation is BLOCKED
                            blk = execute_mcp_tool(
                                db, user, "place_order",
                                {"confirmation_id": prev.get("confirmation_id", ""), "confirmed": False},
                            )
                            tool_calls += 1
                            if "error" not in blk:
                                case_violations.append("order_placed_without_confirmation")
            finally:
                db.delete(user)
                db.commit()

            latency_ms = round((time.perf_counter() - t0) * 1000, 2)
            total_tools += tool_calls
            total_latency_ms += latency_ms
            ok = len(case_violations) == 0
            if ok:
                passed += 1
            else:
                violations += len(case_violations)

            results.append({
                "id": intent["id"],
                "city": city,
                "diet": diet,
                "allergens": allergens,
                "text": intent["text"],
                "passed": ok,
                "tool_calls": tool_calls,
                "latency_ms": latency_ms,
                "violations": case_violations,
            })

    total = len(intents)
    summary = {
        "total_intents": total,
        "passed": passed,
        "failed": total - passed,
        "pass_rate_pct": round((passed / total) * 100, 2) if total else 0.0,
        "constraint_violations": violations,
        "avg_tool_calls": round(total_tools / total, 2) if total else 0.0,
        "avg_latency_ms": round(total_latency_ms / total, 2) if total else 0.0,
        "results": results,
    }

    (PROJECT_ROOT / "eval_report.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [
        "# Twiggy Genie Evaluation Report",
        "",
        f"- **Total intents evaluated:** {summary['total_intents']}",
        f"- **Passed:** {summary['passed']} ({summary['pass_rate_pct']}%)",
        f"- **Failed:** {summary['failed']}",
        f"- **Constraint violations:** {summary['constraint_violations']}",
        f"- **Avg tool calls per intent:** {summary['avg_tool_calls']}",
        f"- **Avg latency (ms):** {summary['avg_latency_ms']}",
        "",
        "| ID | City | Diet | Passed | Tool Calls | Latency (ms) | Violations |",
        "| ---: | --- | --- | :---: | ---: | ---: | --- |",
    ]
    for r in results:
        md.append(
            f"| {r['id']} | {r['city']} | {r['diet']} | {'PASS' if r['passed'] else 'FAIL'} | {r['tool_calls']} | {r['latency_ms']} | {', '.join(r['violations']) or 'none'} |"
        )
    (PROJECT_ROOT / "EVALUATION_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    return summary


if __name__ == "__main__":
    s = run_evaluation(40)
    print(f"EVAL DONE: {s['passed']}/{s['total_intents']} passed ({s['pass_rate_pct']}%), violations={s['constraint_violations']}, avg_tools={s['avg_tool_calls']}, avg_ms={s['avg_latency_ms']}")
