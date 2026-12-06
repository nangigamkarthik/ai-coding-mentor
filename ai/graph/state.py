import operator
from typing import Annotated, Literal, TypedDict

from analyzers.schemas import AnalysisEvidence
from apps.api.app.schemas.reviews import FindingSchema, ReviewStatus


class AgentResult(TypedDict):
    name: str
    status: Literal["SUCCESS", "PARTIAL", "FAILED"]
    findings: list[FindingSchema]
    latency_ms: float
    model: str


class ReviewState(TypedDict, total=False):
    source_code: str
    file_path: str
    evidence: AnalysisEvidence
    agent_results: Annotated[list[AgentResult], operator.add]
    findings: list[FindingSchema]
    conflicts: list[str]
    scores: dict[str, float]
    overall_score: float
    status: ReviewStatus
