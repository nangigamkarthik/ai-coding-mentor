from collections import defaultdict
from uuid import uuid4

from ai.graph.state import ReviewState
from analyzers.schemas import AnalysisEvidence
from apps.api.app.schemas.reviews import Confidence, FindingSchema, Severity, VerificationStatus

SEVERITY_RANK = {value: rank for rank, value in enumerate(reversed(Severity))}


def normalize_rule(rule: str) -> str:
    rule = rule.strip().upper()
    for prefix in ("RUFF", "BANDIT", "RADON"):
        if rule.startswith(f"{prefix}:"):
            return rule.split(":", 1)[1].strip()
    return rule


def issue_key(finding: FindingSchema) -> str:
    rule = normalize_rule(finding.source_rule)
    aliases = {
        "B006": "AST-MUTABLE-DEFAULT",
        "E722": "AST-BARE-EXCEPT",
        "BLE001": "AST-BROAD-EXCEPT",
    }
    if rule in aliases:
        return aliases[rule]
    if rule.startswith("S") and rule[1:].isdigit():
        return "B" + rule[1:]
    if not rule or rule == "LLM-REASONING":
        return " ".join(finding.title.casefold().split())
    return rule


def static_findings(evidence: AnalysisEvidence) -> list[FindingSchema]:
    findings = []
    for item in evidence.static_findings:
        category = "SECURITY" if item.source == "bandit" else "QUALITY"
        findings.append(
            FindingSchema(
                id=str(uuid4()),
                category=category,
                title=item.message,
                severity=Severity(item.severity),
                confidence=Confidence(item.confidence),
                file=evidence.file_path,
                line_start=item.line_start,
                line_end=item.line_end,
                evidence=item.code_snippet or item.message,
                description=item.message,
                impact="This rule flags a pattern worth reviewing.",
                recommendation="Review the indicated line and apply the analyzer rule's guidance.",
                learning_concept=item.message,
                source_rule=item.rule_id,
                detected_by=item.source,
                verification_status=VerificationStatus.CONFIRMED,
            )
        )
    ast_categories = {
        "AST-DYNAMIC-EXEC": "SECURITY",
        "AST-SYNTAX-ERROR": "BUG",
        "AST-MUTABLE-DEFAULT": "QUALITY",
        "AST-BARE-EXCEPT": "QUALITY",
        "AST-BROAD-EXCEPT": "QUALITY",
    }
    for item in evidence.ast_summary.issues:
        findings.append(
            FindingSchema(
                id=str(uuid4()),
                category=ast_categories.get(item.rule_id, "QUALITY"),
                title=item.title,
                severity=Severity(item.severity),
                confidence=Confidence.HIGH,
                file=evidence.file_path,
                line_start=item.line_start,
                line_end=item.line_end,
                evidence=item.evidence,
                description=item.description,
                impact=item.description,
                recommendation="Review the indicated Python construct and prefer an explicit alternative.",
                learning_concept=item.title,
                source_rule=item.rule_id,
                detected_by="ast",
                verification_status=VerificationStatus.CONFIRMED,
            )
        )
    for item in evidence.complexity.functions:
        if item.complexity >= 10:
            findings.append(
                FindingSchema(
                    id=str(uuid4()),
                    category="QUALITY",
                    title=f"High complexity in {item.name}",
                    severity=Severity.MEDIUM,
                    confidence=Confidence.HIGH,
                    file=evidence.file_path,
                    line_start=item.line_start,
                    line_end=item.line_end,
                    evidence=f"Radon complexity {item.complexity} (rank {item.rank})",
                    description="This function has many independent execution paths.",
                    impact="More paths make behavior harder to reason about and test.",
                    recommendation="Extract branches with distinct responsibilities into named functions.",
                    learning_concept="Cyclomatic complexity",
                    source_rule="Radon:COMPLEXITY",
                    detected_by="radon",
                    verification_status=VerificationStatus.CONFIRMED,
                )
            )
    return findings


def aggregate_findings(state: ReviewState) -> ReviewState:
    evidence_findings = static_findings(state["evidence"])
    groups = defaultdict(list)
    for finding in [
        *evidence_findings,
        *(item for run in state.get("agent_results", []) for item in run["findings"]),
    ]:
        issue = issue_key(finding)
        groups[finding.file, finding.line_start, issue].append(finding)

    findings, conflicts = [], []
    for (file, line, issue), candidates in sorted(groups.items()):
        if len({(item.category, item.severity) for item in candidates}) > 1:
            conflicts.append(f"{file}:{line} {issue}: agents disagreed on category or severity")
        findings.append(
            max(
                candidates,
                key=lambda item: (
                    item.verification_status == VerificationStatus.CONFIRMED,
                    item.detected_by in ("ast", "bandit"),
                    SEVERITY_RANK[item.severity],
                    item.detected_by,
                ),
            )
        )
    return {"findings": findings, "conflicts": conflicts}
