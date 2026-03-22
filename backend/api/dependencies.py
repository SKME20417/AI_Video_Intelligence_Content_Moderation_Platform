from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.exceptions import AuthenticationError, AuthorizationError, InvalidTokenError
from backend.core.security import decode_access_token
from backend.db.session import get_db_session
from backend.models.user import UserRole

# ── DB Session Dependency ─────────────────────────────────────────────────────

DBSession = Annotated[AsyncSession, Depends(get_db_session)]


# ── Auth Dependencies ─────────────────────────────────────────────────────────


class AuthenticatedUser:
    def __init__(self, user_id: uuid.UUID, tenant_id: uuid.UUID, role: str, email: str) -> None:
        self.user_id = user_id
        self.tenant_id = tenant_id
        self.role = role
        self.email = email

    def require_role(self, *roles: str) -> None:
        if self.role not in roles:
            raise AuthorizationError(
                f"Role '{self.role}' is not authorized. Required: {roles}"
            )

    @property
    def is_admin(self) -> bool:
        return self.role in (UserRole.ADMIN.value, UserRole.SUPER_ADMIN.value)

    @property
    def is_reviewer(self) -> bool:
        return self.role in (
            UserRole.REVIEWER.value,
            UserRole.ADMIN.value,
            UserRole.SUPER_ADMIN.value,
        )


async def get_current_user(
    authorization: Annotated[str | None, Header()] = None,
) -> AuthenticatedUser:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.removeprefix("Bearer ").strip()
    try:
        payload = decode_access_token(token)
    except InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    tenant_id = payload.get("tenant_id")
    role = payload.get("role", UserRole.REVIEWER.value)
    email = payload.get("email", "")

    if not user_id or not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload.",
        )

    return AuthenticatedUser(
        user_id=uuid.UUID(user_id),
        tenant_id=uuid.UUID(tenant_id),
        role=role,
        email=email,
    )


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


def require_admin(current_user: CurrentUser) -> AuthenticatedUser:
    current_user.require_role(UserRole.ADMIN.value, UserRole.SUPER_ADMIN.value)
    return current_user


def require_reviewer(current_user: CurrentUser) -> AuthenticatedUser:
    current_user.require_role(
        UserRole.REVIEWER.value,
        UserRole.ADMIN.value,
        UserRole.SUPER_ADMIN.value,
    )
    return current_user


AdminUser = Annotated[AuthenticatedUser, Depends(require_admin)]
ReviewerUser = Annotated[AuthenticatedUser, Depends(require_reviewer)]
