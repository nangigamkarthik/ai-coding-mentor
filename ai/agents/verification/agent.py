from ai.graph.nodes.aggregator import normalize_rule, static_findings
from ai.graph.state import ReviewState
from apps.api.app.schemas.reviews import Confidence, VerificationStatus


def verify_findings(state: ReviewState) -> ReviewState:
    evidence = state["evidence"]
    lines = state["source_code"].splitlines()
    verified = []
    supported = {
        (normalize_rule(item.source_rule), item.line_start): item
        for item in static_findings(evidence)
    }
    for finding in state["findings"]:
        rule = normalize_rule(finding.source_rule)
        match = supported.get((rule, finding.line_start))
        if finding.verification_status == VerificationStatus.CONFIRMED and match:
            status, confidence = VerificationStatus.CONFIRMED, match.confidence
        elif (
            finding.file == evidence.file_path
            and 1 <= finding.line_start <= finding.line_end <= len(lines)
            and rule in ("LLM-REASONING", "")
            and finding.evidence.strip()
            and finding.evidence.strip()
            in "\n".join(lines[finding.line_start - 1 : finding.line_end])
        ):
            status, confidence = VerificationStatus.UNCERTAIN, Confidence.LOW
        else:
            status, confidence = VerificationStatus.REJECTED, Confidence.LOW
        verified.append(
            finding.model_copy(
                update={
                    "verified_by": "VerificationAgent",
                    "verification_status": status,
                    "confidence": confidence,
                }
            )
        )
    return {"findings": verified}
