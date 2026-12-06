from typing import Literal

from langchain_core.retrievers import BaseRetriever
from pydantic import BaseModel

from ai.rag.retrieval.retriever import local_documents
from ai.graph.nodes.aggregator import normalize_rule
from apps.api.app.schemas.reviews import FindingSchema

SkillLevel = Literal["BEGINNER", "INTERMEDIATE", "EXPERT"]


class MentorHint(BaseModel):
    level: int
    hint: str
    concept: str
    references: list[dict[str, str]]


def make_hint(
    finding: FindingSchema,
    level: int,
    skill: SkillLevel,
    retriever: BaseRetriever | None = None,
) -> MentorHint:
    query = f"{finding.category} {finding.learning_concept} {finding.title}"
    try:
        documents = retriever.invoke(query) if retriever else []
    except Exception:
        documents = []
    documents = documents or local_documents(query)
    context = documents[0].page_content if documents else finding.description
    concept = finding.learning_concept
    if skill == "BEGINNER":
        intro = f"Start with {concept}. {context}"
    elif skill == "EXPERT":
        intro = f"Evaluate the trade-off behind {concept}. {finding.impact} {context}"
    else:
        intro = f"Apply {concept} to this finding. {context}"
    hints = {
        1: intro,
        2: f"Inspect {finding.file}:{finding.line_start}–{finding.line_end}. {finding.description}",
        3: f"Plan a small change around the flagged lines. {finding.recommendation}",
        4: f"{finding.recommendation} Add a focused test for the behavior before and after the change. {context}",
    }
    examples = {
        "AST-MUTABLE-DEFAULT": "def collect(items=None):\n    if items is None:\n        items = []\n    return items",
        "F401": "For an unused 'import math' above 'print(1)', the corrected file contains just print(1).",
        "AST-BARE-EXCEPT": "try:\n    value = int(text)\nexcept ValueError:\n    value = None",
        "AST-BROAD-EXCEPT": "try:\n    first = items[0]\nexcept IndexError:\n    first = None",
        "B101": "if value < 0:\n    raise ValueError('Expected a non-negative value')",
        "B608": "cursor.execute('SELECT name FROM users WHERE id = ?', (user_id,))",
        "F821": "def area(radius):\n    from math import pi\n    return pi * radius ** 2",
    }
    example = examples.get(normalize_rule(finding.source_rule))
    if level == 4 and example:
        hints[4] = f"{finding.recommendation}\n\nExample\n{example}\n\n{context}"
    return MentorHint(
        level=level,
        hint=hints[level],
        concept=concept,
        references=[doc.metadata for doc in documents],
    )
