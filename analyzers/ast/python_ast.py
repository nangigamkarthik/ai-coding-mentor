import ast
from typing import List, Set
from analyzers.schemas import (
    ASTClassInfo,
    ASTFunctionInfo,
    ASTImportInfo,
    ASTIssue,
    ASTSummary,
)

# Risk signal keyword mappings for conditional LangGraph routing
_RISK_MODULE_MAP = {
    "sqlite3": "database_access",
    "sqlalchemy": "database_access",
    "psycopg": "database_access",
    "psycopg2": "database_access",
    "asyncpg": "database_access",
    "pymongo": "database_access",
    "requests": "network_calls",
    "httpx": "network_calls",
    "urllib": "network_calls",
    "aiohttp": "network_calls",
    "socket": "network_calls",
    "threading": "concurrency",
    "multiprocessing": "concurrency",
    "asyncio": "concurrency",
    "concurrent": "concurrency",
    "jwt": "auth_code",
    "bcrypt": "auth_code",
    "passlib": "auth_code",
    "hashlib": "auth_code",
    "hmac": "auth_code",
    "secrets": "auth_code",
    "subprocess": "system_execution",
    "os": "system_execution",
    "pickle": "unsafe_deserialization",
    "yaml": "unsafe_deserialization",
}


def _unparse_safe(node: ast.AST | None) -> str | None:
    if node is None:
        return None
    try:
        return ast.unparse(node)
    except Exception:
        return None


class _StructuralVisitor(ast.NodeVisitor):
    """AST visitor extracting structural metadata, anti-patterns, and risk signals."""

    def __init__(self, source_lines: List[str]) -> None:
        self.source_lines = source_lines
        self.functions: List[ASTFunctionInfo] = []
        self.classes: List[ASTClassInfo] = []
        self.imports: List[ASTImportInfo] = []
        self.calls: List[str] = []
        self.issues: List[ASTIssue] = []
        self.risk_signals: Set[str] = set()
        self.branches_count = 0
        self.loops_count = 0
        self.try_except_count = 0
        self.max_nesting_depth = 0
        self._current_depth = 0

    def _enter_block(self) -> None:
        self._current_depth += 1
        if self._current_depth > self.max_nesting_depth:
            self.max_nesting_depth = self._current_depth

    def _exit_block(self) -> None:
        self._current_depth -= 1

    def _get_line(self, lineno: int) -> str:
        if 1 <= lineno <= len(self.source_lines):
            return self.source_lines[lineno - 1].strip()
        return ""

    def _handle_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef, is_async: bool) -> None:
        args = [a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs]
        if node.args.vararg:
            args.append(f"*{node.args.vararg.arg}")
        if node.args.kwarg:
            args.append(f"**{node.args.kwarg.arg}")

        decorators = [d for d in (_unparse_safe(dec) for dec in node.decorator_list) if d]
        has_docstring = ast.get_docstring(node) is not None

        self.functions.append(
            ASTFunctionInfo(
                name=node.name,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                args=args,
                is_async=is_async,
                has_docstring=has_docstring,
                decorators=decorators,
                return_annotation=_unparse_safe(node.returns),
            )
        )

        # Detect mutable default arguments (list, dict, set literals)
        all_defaults = list(node.args.defaults) + [d for d in node.args.kw_defaults if d is not None]
        for default in all_defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.issues.append(
                    ASTIssue(
                        rule_id="AST-MUTABLE-DEFAULT",
                        title="Mutable default argument in function definition",
                        severity="MEDIUM",
                        line_start=node.lineno,
                        line_end=node.lineno,
                        evidence=self._get_line(node.lineno),
                        description=(
                            f"Function '{node.name}' uses a mutable literal as a default argument. "
                            "Mutable defaults are shared across all calls."
                        ),
                    )
                )

        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._handle_function(node, is_async=False)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._handle_function(node, is_async=True)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        bases = [b for b in (_unparse_safe(base) for base in node.bases) if b]
        methods = [
            item.name
            for item in node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        self.classes.append(
            ASTClassInfo(
                name=node.name,
                line_start=node.lineno,
                line_end=node.end_lineno or node.lineno,
                bases=bases,
                methods=methods,
            )
        )
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_Import(self, node: ast.Import) -> None:
        names = [alias.name for alias in node.names]
        for name in names:
            root_mod = name.split(".")[0]
            if root_mod in _RISK_MODULE_MAP:
                self.risk_signals.add(_RISK_MODULE_MAP[root_mod])
            self.imports.append(ASTImportInfo(module=name, names=[name], line=node.lineno))
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        module = node.module or ""
        root_mod = module.split(".")[0]
        if root_mod in _RISK_MODULE_MAP:
            self.risk_signals.add(_RISK_MODULE_MAP[root_mod])
        names = [alias.name for alias in node.names]
        self.imports.append(ASTImportInfo(module=module, names=names, line=node.lineno))
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        call_name = _unparse_safe(node.func)
        if call_name:
            self.calls.append(call_name)
            if call_name in {"eval", "exec"}:
                self.risk_signals.add("unsafe_execution")
                self.issues.append(
                    ASTIssue(
                        rule_id="AST-DYNAMIC-EXEC",
                        title=f"Dynamic code execution via '{call_name}()'",
                        severity="HIGH",
                        line_start=node.lineno,
                        line_end=node.end_lineno or node.lineno,
                        evidence=self._get_line(node.lineno),
                        description=f"Calling '{call_name}()' executes arbitrary strings as Python code.",
                    )
                )
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        self.branches_count += 1
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_For(self, node: ast.For) -> None:
        self.loops_count += 1
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self.loops_count += 1
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_While(self, node: ast.While) -> None:
        self.loops_count += 1
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_Try(self, node: ast.Try) -> None:
        self.try_except_count += 1
        self._enter_block()
        self.generic_visit(node)
        self._exit_block()

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.type is None:
            self.issues.append(
                ASTIssue(
                    rule_id="AST-BARE-EXCEPT",
                    title="Bare 'except:' clause catches all exceptions",
                    severity="MEDIUM",
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    evidence=self._get_line(node.lineno),
                    description=(
                        "Bare 'except:' catches SystemExit and KeyboardInterrupt, masking critical errors."
                    ),
                )
            )
        elif isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}:
            self.issues.append(
                ASTIssue(
                    rule_id="AST-BROAD-EXCEPT",
                    title=f"Broad exception handler catches '{node.type.id}'",
                    severity="LOW",
                    line_start=node.lineno,
                    line_end=node.end_lineno or node.lineno,
                    evidence=self._get_line(node.lineno),
                    description="Catching broad exceptions can hide unexpected bugs; prefer specific exception types.",
                )
            )
        self.generic_visit(node)


class PythonASTAnalyzer:
    """Deterministic Python AST analyzer producing structural evidence."""

    def analyze(self, source_code: str) -> ASTSummary:
        source_lines = source_code.splitlines()
        try:
            tree = ast.parse(source_code)
        except SyntaxError as exc:
            return ASTSummary(
                has_syntax_errors=True,
                syntax_errors=[f"Line {exc.lineno}: {exc.msg}"],
                issues=[
                    ASTIssue(
                        rule_id="AST-SYNTAX-ERROR",
                        title="Python syntax error",
                        severity="CRITICAL",
                        line_start=exc.lineno or 1,
                        line_end=exc.lineno or 1,
                        evidence=(exc.text or "").strip(),
                        description=f"SyntaxError: {exc.msg}",
                    )
                ],
            )

        visitor = _StructuralVisitor(source_lines)
        visitor.visit(tree)

        return ASTSummary(
            has_syntax_errors=False,
            functions=visitor.functions,
            classes=visitor.classes,
            imports=visitor.imports,
            calls=sorted(set(visitor.calls)),
            branches_count=visitor.branches_count,
            loops_count=visitor.loops_count,
            try_except_count=visitor.try_except_count,
            max_nesting_depth=visitor.max_nesting_depth,
            issues=visitor.issues,
            risk_signals=sorted(visitor.risk_signals),
        )
