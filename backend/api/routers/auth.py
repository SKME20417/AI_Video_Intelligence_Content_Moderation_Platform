from __future__ import annotations

from fastapi import APIRouter, status
from sqlalchemy import select

from backend.api.dependencies import DBSession
from backend.core.exceptions import AuthenticationError
from backend.core.security import create_access_token, verify_password
from backend.models.user import User
from backend.schemas.user import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Obtain access token via email/password",
)
async def login(
    body: LoginRequest,
    session: DBSession,
) -> TokenResponse:
    result = await session.execute(
        select(User).where(User.email == body.email, User.deleted_at.is_(None))
    )
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        raise AuthenticationError("Invalid credentials.")

    if not verify_password(body.password, user.hashed_password):
        raise AuthenticationError("Invalid credentials.")

    if not user.is_active:
        raise AuthenticationError("Account is inactive.")

    token = create_access_token(
        subject=str(user.id),
        tenant_id=str(user.tenant_id),
        role=user.role,
        extra_claims={"email": user.email},
    )

    return TokenResponse(access_token=token, expires_in=3600)
