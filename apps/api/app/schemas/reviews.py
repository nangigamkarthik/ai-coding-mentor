from datetime import datetime, timezone
from enum import Enum
from pathlib import PurePosixPath
from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"


class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class VerificationStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    UNCERTAIN = "UNCERTAIN"


class ReviewStatus(str, Enum):
    QUEUED = "QUEUED"
    PARSING = "PARSING"
    STATIC_ANALYSIS = "STATIC_ANALYSIS"
    ROUTING = "ROUTING"
    RUNNING_AGENTS = "RUNNING_AGENTS"
    AGGREGATING = "AGGREGATING"
    VERIFYING = "VERIFYING"
    MENTORING = "MENTORING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    PARTIAL = "PARTIAL"


class FindingSchema(BaseModel):
    id: str = Field(..., description="Unique finding ID")
    category: str = Field(..., description="Finding category: QUALITY, BUG, SECURITY, TESTING")
    title: str = Field(..., description="Concise finding headline")
    severity: Severity = Field(..., description="Severity level")
    confidence: Confidence = Field(..., description="Confidence rating")
    file: str = Field(..., description="File path relative to repository or submission")
    line_start: int = Field(..., ge=1, description="Starting line number")
    line_end: int = Field(..., ge=1, description="Ending line number")
    evidence: str = Field(..., description="Deterministic or code snippet evidence")
    description: str = Field(..., description="Detailed explanation of the issue")
    impact: str = Field(..., description="Impact on reliability, security, or maintainability")
    recommendation: str = Field(..., description="Actionable recommendation for improvement")
    learning_concept: str = Field(..., description="Core engineering concept to learn")
    source_rule: str = Field(..., description="Static analyzer rule ID or guideline source")
    detected_by: str = Field(..., description="Agent or analyzer that flagged the issue")
    verified_by: Optional[str] = Field(None, description="Verification agent or validator")
    verification_status: VerificationStatus = Field(
        default=VerificationStatus.CONFIRMED,
        description="Verification outcome: CONFIRMED, REJECTED, UNCERTAIN",
    )


class ReviewCreate(BaseModel):
    project_id: Optional[str] = Field(None, description="Associated project ID if any")
    source_code: str = Field(..., min_length=1, description="Source code to analyze")
    language: str = Field(default="python", description="Language of the code (Python for MVP)")
    file_path: str = Field(default="main.py", max_length=255, description="Virtual file name / relative path")

    @field_validator("source_code")
    @classmethod
    def validate_source_code_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("source_code cannot be empty or whitespace only.")
        return v

    @field_validator("language")
    @classmethod
    def normalize_language(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("file_path")
    @classmethod
    def sanitize_file_path(cls, v: str) -> str:
        cleaned = v.strip().replace("\\", "/")
        if not cleaned or "\x00" in cleaned:
            raise ValueError("Invalid file_path.")
        if cleaned.startswith("/") or ".." in PurePosixPath(cleaned).parts:
            raise ValueError("file_path must be a relative path without '..' traversal.")
        return cleaned


class CodeSubmissionResponse(BaseModel):
    review_id: str
    file_path: str
    language: str
    source_code: str
    line_count: int
    size_bytes: int
    content_hash: str
    created_at: datetime


class ReviewResponse(BaseModel):
    id: str
    project_id: Optional[str] = None
    status: ReviewStatus
    language: str
    overall_score: Optional[float] = None
    scores: Optional[Dict[str, float]] = None
    findings_count: int = 0
    conflicts: list[str] = Field(default_factory=list)
    specialist_status: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None


class ReviewListResponse(BaseModel):
    total: int
    reviews: List[ReviewResponse]


class ReviewStatusResponse(BaseModel):
    id: str
    status: ReviewStatus
    current_step: Optional[str] = None
    progress_percent: int = Field(ge=0, le=100)
    created_at: datetime
    completed_at: Optional[datetime] = None


class ReviewFindingsResponse(BaseModel):
    review_id: str
    total_findings: int
    findings: List[FindingSchema]
