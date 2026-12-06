from fastapi import APIRouter, Depends, status
from apps.api.app.schemas.auth import (
    RefreshTokenRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from apps.api.app.services.auth_service import AuthService, get_auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new developer account",
)
def register(
    user_in: UserRegister,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserResponse:
    return auth_service.register_user(user_in)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate and obtain access/refresh tokens",
)
def login(
    login_in: UserLogin,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return auth_service.authenticate_user(login_in)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token using valid refresh token",
)
def refresh_token(
    refresh_in: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    return auth_service.refresh_tokens(refresh_in.refresh_token)


@router.post(
    "/logout",
    summary="Logout user session",
)
async def logout() -> dict:
    return {"status": "logged_out", "message": "Successfully logged out."}
