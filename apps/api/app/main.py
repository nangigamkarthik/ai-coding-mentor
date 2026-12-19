import time
import uuid
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from apps.api.app.api.v1.router import api_v1_router
from apps.api.app.core.config import get_settings
from apps.api.app.core.logging import setup_logging
from apps.api.app.core.errors import (
    AppException,
    app_exception_handler,
    generic_exception_handler,
    validation_exception_handler,
)


def create_app(*, serve_dashboard: bool = False) -> FastAPI:
    settings = get_settings()
    setup_logging()

    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=(
            "CodeMentor AI API — Multi-Agent AI Code Review & Developer Learning Platform.\n\n"
            "Combines deterministic code analysis, AST inspection, LangGraph multi-agent reasoning, "
            "verification, and pedagogical mentoring."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
    )

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request ID and Timing Middleware
    @app.middleware("http")
    async def request_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        start_time = time.time()

        response = await call_next(request)

        process_time_ms = round((time.time() - start_time) * 1000, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = str(process_time_ms)
        return response

    # Global Exception Handlers conforming to Error Contract
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)

    # API Routers
    app.include_router(api_v1_router, prefix=settings.API_V1_STR)

    if serve_dashboard:
        from fastapi.staticfiles import StaticFiles

        app.mount("/", StaticFiles(directory="public", html=True), name="dashboard")
        return app

    # Top-level root endpoint
    @app.get("/", tags=["Root"])
    async def root():
        return {
            "name": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "status": "online",
            "docs": "/docs",
            "api_v1": settings.API_V1_STR,
        }

    return app


app = create_app()
