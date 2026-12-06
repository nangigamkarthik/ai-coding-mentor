from fastapi import APIRouter
from apps.api.app.api.v1.auth import router as auth_router
from apps.api.app.api.v1.health import router as health_router
from apps.api.app.api.v1.mentor import router as mentor_router
from apps.api.app.api.v1.projects import router as projects_router
from apps.api.app.api.v1.reviews import router as reviews_router
from apps.api.app.api.v1.users import router as users_router
from apps.api.app.github.webhook import router as github_router

api_v1_router = APIRouter()

api_v1_router.include_router(health_router)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(projects_router)
api_v1_router.include_router(reviews_router)
api_v1_router.include_router(mentor_router)
api_v1_router.include_router(github_router)
