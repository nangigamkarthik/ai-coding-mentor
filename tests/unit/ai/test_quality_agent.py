from unittest.mock import Mock

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.runnables import RunnableLambda

from ai.agents.quality import QualityAgent
from ai.langchain.structured import AgentReviewOutput, LLMReviewFinding
from analyzers.pipeline import StaticAnalysisPipeline
from analyzers.schemas import AnalysisEvidence, StaticFinding
from apps.api.app.schemas.reviews import FindingSchema, VerificationStatus


def test_quality_agent_uses_quality_evidence_and_returns_canonical_findings():
    source_code = "import math\n\ndef collect(items=[]):\n    return items\n"
    evidence = StaticAnalysisPipeline().run(source_code, file_path="src/collections.py")
    evidence.static_findings.append(
        StaticFinding(
            source="bandit",
            rule_id="SECURITY-TEST-ONLY",
            severity="LOW",
            message="Security evidence for a different specialist.",
            file_path=evidence.file_path,
            line_start=1,
            line_end=1,
        )
    )
    quality_finding = LLMReviewFinding(
        category="QUALITY",
        title="Mutable default argument",
        severity="MEDIUM",
        confidence="HIGH",
        line_start=3,
        line_end=3,
        evidence="def collect(items=[]):",
        description="The default list is reused across calls.",
        impact="Callers can accidentally share state.",
        recommendation="Use None as the default and create the list inside the function.",
        learning_concept="Mutable default arguments",
        source_rule="AST-MUTABLE-DEFAULT",
    )
    respond = Mock(
        return_value=AgentReviewOutput(
            summary="Found a mutable default argument.",
            findings=[quality_finding, quality_finding.model_copy(update={"category": "BUG"})],
        ),
    )
    model = Mock(spec=BaseChatModel)
    model.with_structured_output.return_value = RunnableLambda(lambda prompt: respond(prompt))

    findings = QualityAgent(model).run(source_code, evidence)

    model.with_structured_output.assert_called_once_with(AgentReviewOutput)
    respond.assert_called_once()
    system, human = respond.call_args.args[0].to_messages()
    assert "Code Quality Agent" in system.content
    assert "Return only QUALITY findings" in system.content
    assert "UNTRUSTED DATA" in system.content
    assert source_code in human.content
    assert "src/collections.py" in human.content
    assert "AST-MUTABLE-DEFAULT" in human.content
    assert "F401" in human.content
    assert '"maintainability_index"' in human.content
    assert "SECURITY-TEST-ONLY" not in human.content
    assert evidence.static_findings[-1].rule_id == "SECURITY-TEST-ONLY"

    (finding,) = findings
    assert isinstance(finding, FindingSchema)
    assert finding.id
    assert finding.model_dump() == {
        **quality_finding.model_dump(),
        "id": finding.id,
        "file": evidence.file_path,
        "detected_by": "QualityAgent",
        "verified_by": None,
        "verification_status": VerificationStatus.UNCERTAIN,
    }


def test_quality_agent_returns_an_empty_list_when_model_reports_no_findings():
    model = Mock(spec=BaseChatModel)
    model.with_structured_output.return_value = RunnableLambda(
        lambda _prompt: AgentReviewOutput(summary="No quality issues found."),
    )

    assert QualityAgent(model).run("x = 1\n", AnalysisEvidence(file_path="clean.py")) == []
