from ai.graph.state import ReviewState
from apps.api.app.schemas.reviews import ReviewStatus, Severity, VerificationStatus

DIMENSIONS = {
    "BUG": "correctness",
    "SECURITY": "security",
    "QUALITY": "maintainability",
    "TESTING": "testing",
}
PENALTIES = {
    Severity.INFO: 0,
    Severity.LOW: 3,
    Severity.MEDIUM: 8,
    Severity.HIGH: 16,
    Severity.CRITICAL: 30,
}


def score_review(state: ReviewState) -> ReviewState:
    scores = dict.fromkeys(DIMENSIONS.values(), 100.0)
    for finding in state["findings"]:
        if finding.verification_status == VerificationStatus.CONFIRMED:
            dimension = DIMENSIONS[finding.category]
            scores[dimension] = max(0.0, scores[dimension] - PENALTIES[finding.severity])
    statuses = [run["status"] for run in state.get("agent_results", [])]
    tool_statuses = state["evidence"].tool_statuses.values()
    unavailable = any(status == "FAILED" for status in tool_statuses)
    if tool_statuses and all(status == "FAILED" for status in tool_statuses):
        status = ReviewStatus.FAILED
    elif unavailable or any(status != "SUCCESS" for status in statuses):
        status = ReviewStatus.PARTIAL
    else:
        status = ReviewStatus.COMPLETED
    return {"scores": scores, "overall_score": sum(scores.values()) / len(scores), "status": status}
