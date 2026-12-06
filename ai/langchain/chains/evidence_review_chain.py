import json
from typing import Any, Dict
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from ai.langchain.prompts.review_prompts import build_evidence_review_prompt
from ai.langchain.structured.findings import AgentReviewOutput
from analyzers.schemas import AnalysisEvidence


def format_evidence_inputs(source_code: str, evidence: AnalysisEvidence) -> Dict[str, str]:
    """Convert deterministic AnalysisEvidence into prompt template variables."""
    ast_json = evidence.ast_summary.model_dump_json(indent=2)
    static_json = json.dumps([f.model_dump() for f in evidence.static_findings], indent=2)
    complexity_json = evidence.complexity.model_dump_json(indent=2)

    return {
        "file_path": evidence.file_path,
        "ast_summary": ast_json,
        "static_findings": static_json,
        "complexity_summary": complexity_json,
        "source_code": source_code,
    }


def build_structured_review_chain(
    llm: BaseChatModel,
    prompt: ChatPromptTemplate,
) -> Runnable[Dict[str, Any], AgentReviewOutput]:
    """Compose a LangChain LCEL pipeline: Prompt -> ChatModel with Structured Output."""
    structured_llm = llm.with_structured_output(AgentReviewOutput)
    return prompt | structured_llm


def run_evidence_review(
    llm: BaseChatModel,
    source_code: str,
    evidence: AnalysisEvidence,
    role_name: str = "Code Quality Specialist",
    focus_areas: str = "readability, maintainability, naming, code smells, and SOLID principles",
) -> AgentReviewOutput:
    """Execute the end-to-end LangChain structured review chain over deterministic evidence."""
    prompt = build_evidence_review_prompt(role_name=role_name, focus_areas=focus_areas)
    chain = build_structured_review_chain(llm=llm, prompt=prompt)
    inputs = format_evidence_inputs(source_code=source_code, evidence=evidence)
    return chain.invoke(inputs)
