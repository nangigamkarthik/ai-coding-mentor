from datetime import datetime, timezone
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str
    details: Optional[Dict[str, Any]] = None


class APIErrorResponse(BaseModel):
    error: ErrorDetail


class HealthServiceStatus(BaseModel):
    database: str = "operational"
    redis: str = "operational"
    qdrant: str = "operational"


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "0.1.0"
    environment: str = "development"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    services: HealthServiceStatus = Field(default_factory=HealthServiceStatus)
