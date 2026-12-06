from langchain_core.tools import tool
from analyzers.ast.python_ast import PythonASTAnalyzer
from analyzers.complexity.radon_analyzer import ComplexityAnalyzer


@tool
def inspect_python_ast(source_code: str) -> str:
    """Parse Python source code with AST and return structural metadata, anti-patterns, and risk signals as JSON."""
    summary = PythonASTAnalyzer().analyze(source_code)
    return summary.model_dump_json(indent=2)


@tool
def inspect_complexity(source_code: str) -> str:
    """Compute Radon cyclomatic complexity and maintainability index for Python source code as JSON."""
    summary = ComplexityAnalyzer().analyze(source_code)
    return summary.model_dump_json(indent=2)
