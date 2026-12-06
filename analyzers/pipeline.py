from typing import Dict, List, Set
from analyzers.ast.python_ast import PythonASTAnalyzer
from analyzers.complexity.radon_analyzer import ComplexityAnalyzer
from analyzers.schemas import AnalysisEvidence, StaticFinding
from analyzers.static.bandit_adapter import BanditAdapter
from analyzers.static.ruff_adapter import RuffAdapter


class StaticAnalysisPipeline:
    """Level 1 Deterministic Evidence Engine combining AST, Ruff, Bandit, and Radon."""

    def __init__(self) -> None:
        self.ast_analyzer = PythonASTAnalyzer()
        self.ruff_adapter = RuffAdapter()
        self.bandit_adapter = BanditAdapter()
        self.complexity_analyzer = ComplexityAnalyzer()

    def run(self, source_code: str, file_path: str = "main.py") -> AnalysisEvidence:
        tool_statuses: Dict[str, str] = {}
        errors: List[str] = []
        static_findings: List[StaticFinding] = []

        # 1. Python AST
        ast_summary = self.ast_analyzer.analyze(source_code)
        tool_statuses["ast"] = "SYNTAX_ERROR" if ast_summary.has_syntax_errors else "SUCCESS"

        # 2. Ruff
        try:
            ruff_findings = self.ruff_adapter.analyze(source_code, file_path=file_path)
            static_findings.extend(ruff_findings)
            tool_statuses["ruff"] = "SUCCESS"
        except Exception as exc:
            tool_statuses["ruff"] = "FAILED"
            errors.append(f"ruff: {exc}")

        # 3. Bandit
        try:
            bandit_findings = self.bandit_adapter.analyze(source_code, file_path=file_path)
            static_findings.extend(bandit_findings)
            tool_statuses["bandit"] = "SUCCESS"
        except Exception as exc:
            tool_statuses["bandit"] = "FAILED"
            errors.append(f"bandit: {exc}")

        # 4. Radon Complexity
        try:
            complexity = self.complexity_analyzer.analyze(source_code)
            tool_statuses["radon"] = "SUCCESS"
        except Exception as exc:
            from analyzers.schemas import ComplexitySummary

            complexity = ComplexitySummary()
            tool_statuses["radon"] = "FAILED"
            errors.append(f"radon: {exc}")

        # Aggregate risk signals for LangGraph conditional routing
        risk_signals: Set[str] = set(ast_summary.risk_signals)
        if complexity.max_complexity >= 10 or ast_summary.max_nesting_depth >= 4:
            risk_signals.add("high_complexity")
        if any(f.source == "bandit" or f.severity in ("CRITICAL", "HIGH") for f in static_findings):
            risk_signals.add("security_findings")

        return AnalysisEvidence(
            file_path=file_path,
            language="python",
            ast_summary=ast_summary,
            static_findings=static_findings,
            complexity=complexity,
            risk_signals=sorted(risk_signals),
            tool_statuses=tool_statuses,
            errors=errors,
        )
