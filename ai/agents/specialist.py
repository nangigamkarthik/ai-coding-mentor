from langchain_core.language_models.chat_models import BaseChatModel

from ai.langchain.chains import build_structured_review_chain, format_evidence_inputs
from ai.langchain.prompts.review_prompts import build_evidence_review_prompt
from ai.langchain.structured import to_canonical_finding
from analyzers.schemas import AnalysisEvidence
from apps.api.app.schemas.reviews import FindingSchema


class SpecialistAgent:
    category: str
    focus: str

    def __init__(self, llm: BaseChatModel) -> None:
        prompt = build_evidence_review_prompt(
            role_name=type(self).__name__,
            focus_areas=f"{self.focus} Return only {self.category} findings.",
        )
        self._chain = build_structured_review_chain(llm, prompt)

    def run(self, source_code: str, evidence: AnalysisEvidence) -> list[FindingSchema]:
        output = self._chain.invoke(format_evidence_inputs(source_code, evidence))
        return [
            to_canonical_finding(item, evidence.file_path, type(self).__name__)
            for item in output.findings
            if item.category == self.category
        ]
