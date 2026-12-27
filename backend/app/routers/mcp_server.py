"""Remote Streamable HTTP MCP server mounted at /mcp with per-user Bearer auth."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import get_current_user
from app.services.mcp_tools import MCP_TOOL_DEFINITIONS, execute_mcp_tool

router = APIRouter(tags=["MCP Server"])

MCP_PROTOCOL_VERSION = "2025-03-26"


@router.get("/mcp")
def mcp_info(current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Metadata endpoint for authenticated MCP clients."""
    return {
        "name": "twiggy-genie-mcp",
        "version": "1.0.0",
        "protocolVersion": MCP_PROTOCOL_VERSION,
        "transport": "streamable-http",
        "user_id": current_user.id,
        "tools": [t["name"] for t in MCP_TOOL_DEFINITIONS],
    }


@router.post("/mcp")
async def mcp_endpoint(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    """JSON-RPC 2.0 Streamable HTTP endpoint supporting initialize, tools/list, and tools/call."""
    try:
        body = await request.json()
    except Exception:
        return JSONResponse(
            status_code=400,
            content={"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
        )

    req_id = body.get("id")
    method = body.get("method")
    params = body.get("params") or {}

    if method == "initialize":
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "serverInfo": {"name": "twiggy-genie-mcp", "version": "1.0.0"},
                    "capabilities": {"tools": {"listChanged": False}},
                },
            }
        )

    if method == "notifications/initialized":
        return JSONResponse(content={"jsonrpc": "2.0", "id": req_id, "result": {}})

    if method == "tools/list":
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": MCP_TOOL_DEFINITIONS},
            }
        )

    if method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments") or {}
        if not tool_name:
            return JSONResponse(
                content={
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": "Missing tool name"},
                }
            )
        result = execute_mcp_tool(db, current_user, str(tool_name), dict(arguments))
        is_error = "error" in result
        return JSONResponse(
            content={
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(result, default=str)}],
                    "structuredContent": result,
                    "isError": is_error,
                },
            }
        )

    return JSONResponse(
        content={
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }
    )
