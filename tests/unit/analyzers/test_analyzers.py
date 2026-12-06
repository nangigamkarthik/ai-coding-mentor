from analyzers.ast.python_ast import PythonASTAnalyzer
from analyzers.complexity.radon_analyzer import ComplexityAnalyzer
from analyzers.pipeline import StaticAnalysisPipeline
from analyzers.static.bandit_adapter import BanditAdapter
from analyzers.static.ruff_adapter import RuffAdapter


def test_python_ast_analyzer_extracts_structure_and_issues():
    code = '''
import sqlite3
import requests

def fetch_user(user_id, cache=[]):
    """Fetch user from DB."""
    try:
        conn = sqlite3.connect("app.db")
        return conn.execute(f"SELECT * FROM users WHERE id = {user_id}").fetchall()
    except:
        return None
'''
    analyzer = PythonASTAnalyzer()
    summary = analyzer.analyze(code)

    assert summary.has_syntax_errors is False
    assert len(summary.functions) == 1
    assert summary.functions[0].name == "fetch_user"
    assert summary.functions[0].has_docstring is True
    assert "database_access" in summary.risk_signals
    assert "network_calls" in summary.risk_signals

    rule_ids = {issue.rule_id for issue in summary.issues}
    assert "AST-MUTABLE-DEFAULT" in rule_ids
    assert "AST-BARE-EXCEPT" in rule_ids


def test_python_ast_handles_syntax_error_gracefully():
    bad_code = "def broken(:\n    pass\n"
    summary = PythonASTAnalyzer().analyze(bad_code)
    assert summary.has_syntax_errors is True
    assert len(summary.syntax_errors) == 1
    assert summary.issues[0].rule_id == "AST-SYNTAX-ERROR"


def test_ruff_adapter_detects_unused_import_and_bare_except():
    code = "import os\n\ntry:\n    x = 1\nexcept:\n    pass\n"
    findings = RuffAdapter().analyze(code, file_path="sample.py")
    rule_ids = {f.rule_id for f in findings}
    assert "Ruff:F401" in rule_ids
    assert any(f.source == "ruff" and f.file_path == "sample.py" for f in findings)


def test_bandit_adapter_detects_security_issues():
    code = (
        "import subprocess\n"
        "def run_cmd(user_input):\n"
        "    subprocess.run(user_input, shell=True)\n"
    )
    findings = BanditAdapter().analyze(code, file_path="sec.py")
    assert len(findings) >= 1
    assert any(f.source == "bandit" and f.rule_id.startswith("Bandit:B6") for f in findings)


def test_complexity_analyzer_computes_radon_metrics():
    code = """
def classify(x):
    if x > 10:
        if x > 20:
            return "high"
        return "mid"
    elif x > 0:
        return "low"
    return "non-positive"
"""
    summary = ComplexityAnalyzer().analyze(code)
    assert summary.loc > 0
    assert summary.maintainability_index > 0
    assert len(summary.functions) == 1
    assert summary.functions[0].name == "classify"
    assert summary.functions[0].complexity >= 4


def test_static_analysis_pipeline_end_to_end():
    code = """
import os
import sqlite3

API_SECRET = "hardcoded_secret_token_value"

def query_db(name, items=[]):
    try:
        conn = sqlite3.connect(":memory:")
        return eval(name)
    except:
        return items
"""
    evidence = StaticAnalysisPipeline().run(code, file_path="vulnerable.py")
    assert evidence.tool_statuses["ast"] == "SUCCESS"
    assert evidence.tool_statuses["ruff"] == "SUCCESS"
    assert evidence.tool_statuses["bandit"] == "SUCCESS"
    assert evidence.tool_statuses["radon"] == "SUCCESS"
    assert evidence.errors == []
    assert "database_access" in evidence.risk_signals
    assert "unsafe_execution" in evidence.risk_signals
    assert "security_findings" in evidence.risk_signals
    assert len(evidence.static_findings) > 0
    assert len(evidence.ast_summary.issues) >= 3
