from ai.graph.state import ReviewState


def select_specialists(state: ReviewState) -> list[str]:
    evidence = state["evidence"]
    if evidence.ast_summary.has_syntax_errors:
        return []

    signals = set(evidence.risk_signals)
    agents = ["quality", "bug"]
    if signals & {
        "database_access",
        "auth_code",
        "unsafe_execution",
        "security_findings",
        "network_calls",
        "system_execution",
        "unsafe_deserialization",
    }:
        agents.append("security")
    if evidence.ast_summary.functions or "high_complexity" in signals:
        agents.append("testing")
    return agents
