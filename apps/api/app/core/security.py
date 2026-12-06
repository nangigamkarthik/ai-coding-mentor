from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import bcrypt
import jwt

from apps.api.app.core.config import get_settings
from apps.api.app.core.errors import UnauthorizedError


def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against hashed password."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False


def create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    additional_claims: Optional[Dict[str, Any]] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + expires_delta

    payload: Dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if additional_claims:
        payload.update(additional_claims)

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(subject: str, additional_claims: Optional[Dict[str, Any]] = None) -> str:
    settings = get_settings()
    delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return create_token(
        subject=subject,
        token_type="access",
        expires_delta=delta,
        additional_claims=additional_claims,
    )


def create_refresh_token(subject: str) -> str:
    settings = get_settings()
    delta = timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return create_token(subject=subject, token_type="refresh", expires_delta=delta)


def decode_token(token: str, expected_type: Optional[str] = None) -> Dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        if expected_type and payload.get("type") != expected_type:
            raise UnauthorizedError(
                code="INVALID_TOKEN_TYPE",
                message=f"Expected token type '{expected_type}', got '{payload.get('type')}'.",
            )
        return payload
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError(code="TOKEN_EXPIRED", message="Authentication token has expired.")
    except jwt.InvalidTokenError:
        raise UnauthorizedError(code="INVALID_TOKEN", message="Could not validate credentials.")
