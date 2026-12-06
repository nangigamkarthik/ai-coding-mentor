from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ASTFunctionInfo(BaseModel):
    name: str
    line_start: int
    line_end: int
    args: List[str] = Field(default_factory=list)
    is_async: bool = False
    has_docstring: bool = False
    decorators: List[str] = Field(default_factory=list)
    return_annotation: Optional[str] = None


class ASTClassInfo(BaseModel):
    name: str
    line_start: int
    line_end: int
    bases: List[str] = Field(default_factory=list)
    methods: List[str] = Field(default_factory=list)


class ASTImportInfo(BaseModel):
    module: str
    names: List[str] = Field(default_factory=list)
    line: int


class ASTIssue(BaseModel):
    rule_id: str
    title: str
    severity: str
    line_start: int
    line_end: int
    evidence: str
    description: str


class ASTSummary(BaseModel):
    has_syntax_errors: bool = False
    syntax_errors: List[str] = Field(default_factory=list)
    functions: List[ASTFunctionInfo] = Field(default_factory=list)
    classes: List[ASTClassInfo] = Field(default_factory=list)
    imports: List[ASTImportInfo] = Field(default_factory=list)
    calls: List[str] = Field(default_factory=list)
    branches_count: int = 0
    loops_count: int = 0
    try_except_count: int = 0
    max_nesting_depth: int = 0
    issues: List[ASTIssue] = Field(default_factory=list)
    risk_signals: List[str] = Field(default_factory=list)


class StaticFinding(BaseModel):
    source: str  # "ruff" or "bandit"
    rule_id: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    confidence: str = "HIGH"
    message: str
    file_path: str
    line_start: int
    line_end: int
    code_snippet: str = ""


class FunctionComplexity(BaseModel):
    name: str
    line_start: int
    line_end: int
    complexity: int
    rank: str  # A, B, C, D, E, F


class ComplexitySummary(BaseModel):
    maintainability_index: float = 100.0
    mi_rank: str = "A"
    loc: int = 0
    lloc: int = 0
    sloc: int = 0
    comments: int = 0
    average_complexity: float = 0.0
    max_complexity: int = 0
    functions: List[FunctionComplexity] = Field(default_factory=list)


class AnalysisEvidence(BaseModel):
    file_path: str
    language: str = "python"
    ast_summary: ASTSummary = Field(default_factory=ASTSummary)
    static_findings: List[StaticFinding] = Field(default_factory=list)
    complexity: ComplexitySummary = Field(default_factory=ComplexitySummary)
    risk_signals: List[str] = Field(default_factory=list)
    tool_statuses: Dict[str, str] = Field(default_factory=dict)
    errors: List[str] = Field(default_factory=list)
