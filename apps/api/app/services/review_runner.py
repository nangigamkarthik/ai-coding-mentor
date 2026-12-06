import logging
from collections.abc import Callable
from functools import lru_cache

from ai.graph.state import ReviewState
from ai.graph.workflow import build_review_graph
from ai.langchain.models import get_chat_model
from apps.api.app.core.config import get_settings
from apps.api.app.schemas.reviews import ReviewStatus

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def review_graph():
    settings = get_settings()
    model = get_chat_model(model_name=settings.REVIEW_MODEL) if settings.OPENAI_API_KEY else None
    return build_review_graph(model)


def run_review(
    source_code: str,
    file_path: str,
    progress: Callable[[ReviewStatus], None] | None = None,
) -> ReviewState:
    initial = {"source_code": source_code, "file_path": file_path}
    try:
        if progress is None:
            return review_graph().invoke(initial)
        stages = {
            "analyze": ReviewStatus.RUNNING_AGENTS,
            "specialist": ReviewStatus.AGGREGATING,
            "aggregate": ReviewStatus.VERIFYING,
        }
        last_status = None
        result: ReviewState = {}
        for mode, payload in review_graph().stream(initial, stream_mode=["updates", "values"]):
            if mode == "values":
                result = payload
            else:
                stage = stages.get(next(iter(payload)))
                if stage and stage != last_status:
                    progress(stage)
                    last_status = stage
        return result
    except Exception as error:
        logger.error("Review workflow failed (%s)", type(error).__name__)
        return {"status": ReviewStatus.FAILED, "findings": []}
