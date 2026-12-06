import logging
from collections.abc import Callable
from time import perf_counter

from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from ai.agents.bug.agent import BugAgent
from ai.agents.judge.agent import score_review
from ai.agents.quality import QualityAgent
from ai.agents.security.agent import SecurityAgent
from ai.agents.testing.agent import TestingAgent
from ai.agents.verification.agent import verify_findings
from ai.graph.nodes.aggregator import aggregate_findings
from ai.graph.nodes.analyze import analyze_code_node
from ai.graph.routers.specialists import select_specialists
from ai.graph.state import ReviewState
from analyzers.schemas import AnalysisEvidence
from apps.api.app.schemas.reviews import FindingSchema

logger = logging.getLogger(__name__)

Agent = Callable[[str, AnalysisEvidence], list[FindingSchema]]


def build_review_graph(llm: BaseChatModel | None = None, *, agents: dict[str, Agent] | None = None):
    if agents is None:
        agents = (
            {}
            if llm is None
            else {
                "quality": QualityAgent(llm).run,
                "bug": BugAgent(llm).run,
                "security": SecurityAgent(llm).run,
                "testing": TestingAgent(llm).run,
            }
        )

    def dispatch(state: ReviewState) -> list[Send] | str:
        names = [name for name in select_specialists(state) if name in agents]
        if not names:
            return "aggregate"
        return [
            Send(
                "specialist",
                {
                    "name": name,
                    "source_code": state["source_code"],
                    "evidence": state["evidence"],
                },
            )
            for name in names
        ]

    def run_specialist(task: dict) -> ReviewState:
        name = task["name"]
        started = perf_counter()
        try:
            findings = agents[name](task["source_code"], task["evidence"])
            status = "PARTIAL" if "FAILED" in task["evidence"].tool_statuses.values() else "SUCCESS"
        except Exception as error:
            logger.warning("Review specialist %s failed (%s)", name, type(error).__name__)
            status, findings = "FAILED", []
        return {
            "agent_results": [
                {
                    "name": name,
                    "status": status,
                    "findings": findings,
                    "latency_ms": (perf_counter() - started) * 1000,
                    "model": str(getattr(llm, "model_name", type(llm).__name__))[:100],
                }
            ]
        }

    graph = StateGraph(ReviewState)
    graph.add_node("analyze", analyze_code_node)
    graph.add_node("specialist", run_specialist)
    graph.add_node("aggregate", aggregate_findings)
    graph.add_node("verify", verify_findings)
    graph.add_node("judge", score_review)
    graph.add_edge(START, "analyze")
    graph.add_conditional_edges("analyze", dispatch, ["specialist", "aggregate"])
    graph.add_edge("specialist", "aggregate")
    graph.add_edge("aggregate", "verify")
    graph.add_edge("verify", "judge")
    graph.add_edge("judge", END)
    return graph.compile()
