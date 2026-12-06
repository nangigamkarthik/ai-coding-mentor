from langchain_core.language_models.chat_models import BaseChatModel

from ai.langchain.chains import build_structured_review_chain, format_evidence_inputs
from ai.langchain.prompts.review_prompts import build_evidence_review_prompt
from ai.langchain.structured import to_canonical_finding
from analyzers.schemas import AnalysisEvidence
from apps.api.app.schemas.reviews import FindingSchema


class QualityAgent:
    """Review Python code quality using AST, Ruff, and Radon evidence."""

    def __init__(self, llm: BaseChatModel) -> None:
        prompt = build_evidence_review_prompt(
            role_name="Code Quality Agent",
            focus_areas=(
                "Python readability, naming, maintainability, complexity, and code smells. "
                "Return only QUALITY findings. Use AST, Ruff, and Radon evidence. "
                "Return an empty findings list when the evidence supports no quality issues."
            ),
        )
        self._chain = build_structured_review_chain(llm, prompt)

    def run(self, source_code: str, evidence: AnalysisEvidence) -> list[FindingSchema]:
        """Return unverified quality findings for the file described by the evidence."""
        ruff_findings = [
            finding for finding in evidence.static_findings if finding.source == "ruff"
        ]
        quality_evidence = evidence.model_copy(
            update={"static_findings": ruff_findings},
        )
        output = self._chain.invoke(format_evidence_inputs(source_code, quality_evidence))
        return [
            to_canonical_finding(finding, file_path=evidence.file_path, detected_by="QualityAgent")
            for finding in output.findings
            if finding.category == "QUALITY"
        ]
