from ai.graph.state import ReviewState
from analyzers.pipeline import StaticAnalysisPipeline


def analyze_code_node(state: ReviewState) -> ReviewState:
    return {
        "evidence": StaticAnalysisPipeline().run(state["source_code"], state["file_path"]),
    }
