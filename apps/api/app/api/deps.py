from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from apps.api.app.core.errors import UnauthorizedError
from apps.api.app.core.config import get_settings
from apps.api.app.core.security import decode_token
from apps.api.app.schemas.auth import UserResponse
from apps.api.app.services.auth_service import AuthService, get_auth_service

http_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    if not credentials or not credentials.credentials:
        raise UnauthorizedError(
            code="NOT_AUTHENTICATED",
            message="Bearer authentication token is missing.",
        )

    token = credentials.credentials
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError(
            code="INVALID_TOKEN",
            message="Token does not contain a valid subject.",
        )

    try:
        user = auth_service.get_user_by_id(user_id)
    except Exception:
        raise UnauthorizedError(
            code="USER_NOT_FOUND",
            message="The authenticated user no longer exists.",
        )

    if not user.is_active:
        raise UnauthorizedError(
            code="INACTIVE_USER",
            message="Inactive user account.",
        )

    return user


def get_review_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(http_bearer),
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse | None:
    if credentials or get_settings().REQUIRE_AUTH or get_settings().PERSISTENCE_ENABLED:
        return get_current_user(credentials, auth_service)
    return None
