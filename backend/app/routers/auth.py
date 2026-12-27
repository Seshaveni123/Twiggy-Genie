"""Authentication and user profile endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import (
    ProfileUpdateRequest,
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserSignupRequest,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    revoke_token,
    validate_strong_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["Auth & Profile"])
_bearer = HTTPBearer(auto_error=False)


def _normalize_allergens(allergens: list[str]) -> list[str]:
    return sorted({a.strip().lower() for a in allergens if a.strip()})


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: UserSignupRequest, db: Session = Depends(get_db)) -> TokenResponse:
    validate_strong_password(payload.password)
    email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(func.lower(User.email) == email))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        id=uuid.uuid4().hex,
        email=email,
        name=payload.name.strip(),
        password_hash=hash_password(payload.password),
        address=payload.address.strip(),
        city=payload.city.strip(),
        diet=payload.diet.strip().lower(),
        allergens=_normalize_allergens(payload.allergens),
        default_budget=payload.default_budget,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token, _, _ = create_access_token(user.id)
    return TokenResponse(token=token, user=UserProfileResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token, _, _ = create_access_token(user.id)
    return TokenResponse(token=token, user=UserProfileResponse.model_validate(user))


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
        )
    revoke_token(db, credentials.credentials)
    return {"status": "logged_out"}


@router.get("/me", response_model=UserProfileResponse)
def get_profile(current_user: User = Depends(get_current_user)) -> UserProfileResponse:
    return UserProfileResponse.model_validate(current_user)


@router.put("/me", response_model=UserProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    if payload.name is not None:
        current_user.name = payload.name.strip()
    if payload.address is not None:
        current_user.address = payload.address.strip()
    if payload.city is not None:
        current_user.city = payload.city.strip()
    if payload.diet is not None:
        current_user.diet = payload.diet.strip().lower()
    if payload.allergens is not None:
        current_user.allergens = _normalize_allergens(payload.allergens)
    if payload.default_budget is not None:
        current_user.default_budget = payload.default_budget

    db.commit()
    db.refresh(current_user)
    return UserProfileResponse.model_validate(current_user)
