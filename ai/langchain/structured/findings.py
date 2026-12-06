import uuid
from typing import List, Literal
from pydantic import BaseModel, Field

from apps.api.app.schemas.reviews import (
    Confidence,
    FindingSchema,
    Severity,
    VerificationStatus,
)


class LLMReviewFinding(BaseModel):
    """Structured finding schema enforced on LLM outputs via with_structured_output()."""

    category: Literal["QUALITY", "BUG", "SECURITY", "TESTING"] = Field(
        ..., description="Domain category of the finding"
    )
    title: str = Field(..., description="Short, clear headline of the issue")
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"] = Field(
        ..., description="Recommended severity based on deterministic evidence"
    )
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = Field(
        ..., description="Confidence level grounded in static/AST evidence"
    )
    line_start: int = Field(..., ge=1, description="1-based starting line number")
    line_end: int = Field(..., ge=1, description="1-based ending line number")
    evidence: str = Field(
        ..., description="Exact code snippet or static analyzer output supporting this finding"
    )
    description: str = Field(..., description="Clear explanation of what is wrong and why")
    impact: str = Field(..., description="Engineering impact on reliability, security, or maintainability")
    recommendation: str = Field(..., description="Actionable improvement steps")
    learning_concept: str = Field(
        ..., description="Core software engineering concept the developer should learn"
    )
    source_rule: str = Field(
        default="LLM-REASONING",
        description="Static rule ID (e.g. 'Bandit:B608', 'Ruff:F401') or 'LLM-REASONING'",
    )


class AgentReviewOutput(BaseModel):
    """Top-level structured response returned by a specialist review chain."""

    summary: str = Field(..., description="Brief 1-2 sentence summary of the review")
    findings: List[LLMReviewFinding] = Field(
        default_factory=list,
        description="List of evidence-backed findings",
    )


def to_canonical_finding(
    llm_finding: LLMReviewFinding,
    file_path: str,
    detected_by: str,
) -> FindingSchema:
    """Convert an LLM structured finding into the canonical platform FindingSchema."""
    return FindingSchema(
        id=str(uuid.uuid4()),
        category=llm_finding.category,
        title=llm_finding.title,
        severity=Severity(llm_finding.severity),
        confidence=Confidence(llm_finding.confidence),
        file=file_path,
        line_start=llm_finding.line_start,
        line_end=max(llm_finding.line_start, llm_finding.line_end),
        evidence=llm_finding.evidence,
        description=llm_finding.description,
        impact=llm_finding.impact,
        recommendation=llm_finding.recommendation,
        learning_concept=llm_finding.learning_concept,
        source_rule=llm_finding.source_rule,
        detected_by=detected_by,
        verified_by=None,
        verification_status=VerificationStatus.UNCERTAIN,
    )
