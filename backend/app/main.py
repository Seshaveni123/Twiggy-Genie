import os
import sys
from pathlib import Path

_BACKEND_DIR = str(Path(__file__).resolve().parent.parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import check_db_connection, get_db
from app.routers import agent, auth, cart, eval as eval_router, groups, mcp_server, menu, orders, restaurants, suggestions
from app.schemas import HealthResponse

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="2.0.0",
    description="Twiggy Genie Phase 2: Commerce, Auth, Profiles, Carts, Orders & Guardrails",
)

import os

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        o.strip()
        for o in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if o.strip()
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(restaurants.router)
app.include_router(menu.router)
app.include_router(auth.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(eval_router.router)
app.include_router(mcp_server.router)
app.include_router(agent.router)
app.include_router(groups.router)
app.include_router(suggestions.router)


@app.get("/", tags=["System"])
def root() -> dict[str, str]:
    return {
        "project": settings.app_name,
        "phase": "Phase 1 - Database & Backend Foundation",
        "status": "ok",
    }


@app.get("/health", response_model=HealthResponse, tags=["System"])
def health(db: Session = Depends(get_db)):
    ok, error = check_db_connection(db)
    payload = HealthResponse(
        status="ok" if ok else "degraded",
        app=settings.app_name,
        database="connected" if ok else "unreachable",
        detail=error,
    )
    if not ok:
        return JSONResponse(status_code=503, content=payload.model_dump())
    return payload
