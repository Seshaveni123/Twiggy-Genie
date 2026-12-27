"""Evaluation token endpoint for automated grading tests."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import create_access_token, hash_password

router = APIRouter(prefix="/api/eval", tags=["Evaluation"])

VALID_DIETS = {"veg", "jain", "eggetarian", "nonveg"}


class EvalProfile(BaseModel):
    diet: str = Field(default="veg")
    allergens: list[str] = Field(default_factory=list)
    city: str = Field(default="Bengaluru")
    budget: int = Field(default=500, ge=0)


class EvalTokenResponse(BaseModel):
    token: str
    user_id: str
    profile: EvalProfile


@router.post("/token", response_model=EvalTokenResponse, status_code=status.HTTP_201_CREATED)
def create_eval_token(payload: dict[str, Any], db: Session = Depends(get_db)) -> EvalTokenResponse:
    """Create a fresh isolated user and return a usable MCP Bearer token.

    Accepts either:
      {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}
    or:
      {"profile": {"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500}}
    """
    raw = payload.get("profile") if isinstance(payload.get("profile"), dict) else payload
    profile = EvalProfile.model_validate(raw)

    diet = profile.diet.strip().lower()
    if diet not in VALID_DIETS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid diet '{profile.diet}'. Must be one of: {sorted(VALID_DIETS)}.",
        )

    uid = uuid.uuid4().hex
    user = User(
        id=uid,
        email=f"eval-{uid}@twiggy.local",
        name=f"Eval User ({diet})",
        password_hash=hash_password(uuid.uuid4().hex),
        address=f"Eval Address, {profile.city}",
        city=profile.city.strip(),
        diet=diet,
        allergens=sorted({a.strip().lower() for a in profile.allergens if a.strip()}),
        default_budget=profile.budget,
    )
    db.add(user)
    db.commit()

    token, _, _ = create_access_token(user.id)
    return EvalTokenResponse(
        token=token,
        user_id=user.id,
        profile=EvalProfile(
            diet=user.diet,
            allergens=user.allergens,
            city=user.city,
            budget=user.default_budget,
        ),
    )
