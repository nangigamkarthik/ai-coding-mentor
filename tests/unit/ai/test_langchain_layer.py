import json
from typing import Any, List, Optional
import pytest
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import RunnableLambda

from ai.langchain.chains.evidence_review_chain import (
    build_structured_review_chain,
    format_evidence_inputs,
    run_evidence_review,
)
from ai.langchain.models.factory import get_chat_model
from ai.langchain.prompts.review_prompts import build_evidence_review_prompt
from ai.langchain.structured.findings import (
    AgentReviewOutput,
    LLMReviewFinding,
    to_canonical_finding,
)
from ai.langchain.tools.ast_tools import inspect_complexity, inspect_python_ast
from analyzers.pipeline import StaticAnalysisPipeline
from apps.api.app.schemas.reviews import VerificationStatus


class FakeStructuredChatModel(BaseChatModel):
    """Deterministic fake ChatModel supporting with_structured_output() for offline unit tests."""

    canned_output: AgentReviewOutput

    @property
    def _llm_type(self) -> str:
        return "fake-structured-chat-model"

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        msg = AIMessage(content=self.canned_output.model_dump_json())
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def with_structured_output(self, schema: Any, **kwargs: Any):
        return RunnableLambda(lambda _input: self.canned_output)


def test_prompt_template_formats_evidence_and_guards_untrusted_code():
    code = "def foo(x=[]):\n    return x\n"
    evidence = StaticAnalysisPipeline().run(code, file_path="demo.py")
    prompt = build_evidence_review_prompt(
        role_name="Code Quality Agent",
        focus_areas="clean code and maintainability",
    )
    inputs = format_evidence_inputs(code, evidence)
    messages = prompt.format_messages(**inputs)

    assert len(messages) == 2
    assert "Code Quality Agent" in messages[0].content
    assert "UNTRUSTED DATA" in messages[0].content
    assert "demo.py" in messages[1].content
    assert "AST-MUTABLE-DEFAULT" in messages[1].content


def test_langchain_ast_and_complexity_tools():
    code = "def add(a, b):\n    return a + b\n"
    ast_json = inspect_python_ast.invoke({"source_code": code})
    ast_data = json.loads(ast_json)
    assert ast_data["functions"][0]["name"] == "add"

    comp_json = inspect_complexity.invoke({"source_code": code})
    comp_data = json.loads(comp_json)
    assert comp_data["loc"] == 2


def test_structured_review_chain_and_canonical_conversion():
    code = "def bad(items=[]):\n    return items\n"
    evidence = StaticAnalysisPipeline().run(code, file_path="sample.py")

    canned = AgentReviewOutput(
        summary="Found 1 mutable default argument issue.",
        findings=[
            LLMReviewFinding(
                category="QUALITY",
                title="Mutable default argument in 'bad'",
                severity="MEDIUM",
                confidence="HIGH",
                line_start=1,
                line_end=1,
                evidence="def bad(items=[]):",
                description="Default list is shared across function invocations.",
                impact="Unexpected state leakage between calls.",
                recommendation="Use None as default and initialize inside the function.",
                learning_concept="Python Mutable Default Arguments",
                source_rule="AST-MUTABLE-DEFAULT",
            )
        ],
    )
    fake_llm = FakeStructuredChatModel(canned_output=canned)

    output = run_evidence_review(
        llm=fake_llm,
        source_code=code,
        evidence=evidence,
        role_name="Code Quality Agent",
        focus_areas="readability and Python best practices",
    )
    assert isinstance(output, AgentReviewOutput)
    assert len(output.findings) == 1

    canonical = to_canonical_finding(
        output.findings[0],
        file_path="sample.py",
        detected_by="QualityAgent",
    )
    assert canonical.file == "sample.py"
    assert canonical.detected_by == "QualityAgent"
    assert canonical.verification_status == VerificationStatus.UNCERTAIN


def test_get_chat_model_requires_api_key_when_unset():
    with pytest.raises(ValueError, match="OPENAI_API_KEY"):
        get_chat_model(api_key="")
