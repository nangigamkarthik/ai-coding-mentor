from datetime import datetime, timezone
from typing import Dict, Optional
import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from apps.api.app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from apps.api.app.schemas.auth import TokenResponse, UserLogin, UserRegister, UserResponse
from database.models import User
from database.runtime import session_factory


class AuthService:
    """Authentication service providing registration, token issuance, and validation."""

    def __init__(self) -> None:
        # In-memory user store for standalone service execution
        self._users: Dict[str, dict] = {}
        self._email_to_id: Dict[str, str] = {}

    def _record(self, *, user_id: str | None = None, email: str | None = None) -> dict | None:
        if get_settings().PERSISTENCE_ENABLED:
            with session_factory()() as session:
                field = User.id == user_id if user_id else User.email == email
                user = session.scalar(select(User).where(field))
                if user:
                    return {column.name: getattr(user, column.name) for column in User.__table__.columns}
                return None
        return self._users.get(user_id or self._email_to_id.get(email, ""))

    def register_user(self, user_in: UserRegister) -> UserResponse:
        email = user_in.email.lower().strip()
        if self._record(email=email):
            raise ConflictError(
                code="EMAIL_ALREADY_EXISTS",
                message=f"User with email '{email}' already exists.",
                details={"email": email},
            )

        user_id = str(uuid.uuid4())
        hashed_pw = hash_password(user_in.password)
        now = datetime.now(timezone.utc)

        user_record = {
            "id": user_id,
            "email": email,
            "password_hash": hashed_pw,
            "display_name": user_in.display_name,
            "skill_level": user_in.skill_level,
            "is_active": True,
            "created_at": now,
        }

        if get_settings().PERSISTENCE_ENABLED:
            try:
                with session_factory().begin() as session:
                    session.add(User(**user_record))
            except IntegrityError as error:
                raise ConflictError(code="EMAIL_ALREADY_EXISTS", message="Email is already registered.") from error
        else:
            self._users[user_id] = user_record
            self._email_to_id[email] = user_id

        return UserResponse(
            id=user_id,
            email=email,
            display_name=user_in.display_name,
            skill_level=user_in.skill_level,
            is_active=True,
            created_at=now,
        )

    def authenticate_user(self, login_in: UserLogin) -> TokenResponse:
        email = login_in.email.lower().strip()
        user_record = self._record(email=email)
        if not user_record:
            raise UnauthorizedError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
            )

        user_id = user_record["id"]
        if not user_record.get("is_active", True):
            raise UnauthorizedError(
                code="INACTIVE_USER",
                message="User account is deactivated.",
            )

        if not verify_password(login_in.password, user_record["password_hash"]):
            raise UnauthorizedError(
                code="INVALID_CREDENTIALS",
                message="Invalid email or password.",
            )

        settings = get_settings()
        access_token = create_access_token(
            subject=user_id,
            additional_claims={"email": email, "display_name": user_record["display_name"]},
        )
        refresh_token = create_refresh_token(subject=user_id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def refresh_tokens(self, refresh_token_str: str) -> TokenResponse:
        payload = decode_token(refresh_token_str, expected_type="refresh")
        user_id = payload.get("sub")

        user_record = self._record(user_id=user_id) if user_id else None
        if not user_record or not user_record["is_active"]:
            raise UnauthorizedError(
                code="INVALID_TOKEN",
                message="User for refresh token no longer exists.",
            )

        settings = get_settings()
        new_access_token = create_access_token(
            subject=user_id,
            additional_claims={"email": user_record["email"], "display_name": user_record["display_name"]},
        )
        new_refresh_token = create_refresh_token(subject=user_id)

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    def get_user_by_id(self, user_id: str) -> UserResponse:
        user_record = self._record(user_id=user_id)
        if not user_record:
            raise NotFoundError(
                code="USER_NOT_FOUND",
                message=f"User with ID '{user_id}' does not exist.",
            )
        return UserResponse(
            id=user_record["id"],
            email=user_record["email"],
            display_name=user_record["display_name"],
            skill_level=user_record["skill_level"],
            is_active=user_record["is_active"],
            created_at=user_record["created_at"],
        )


_auth_service = AuthService()


def get_auth_service() -> AuthService:
    return _auth_service
