from typing import List
from radon.complexity import cc_rank, cc_visit
from radon.metrics import mi_rank, mi_visit
from radon.raw import analyze as raw_analyze
from analyzers.schemas import ComplexitySummary, FunctionComplexity


class ComplexityAnalyzer:
    """Deterministic complexity and maintainability analyzer using Radon."""

    def analyze(self, source_code: str) -> ComplexitySummary:
        try:
            raw = raw_analyze(source_code)
            blocks = cc_visit(source_code)
            mi_score = float(mi_visit(source_code, multi=True))
        except SyntaxError:
            return ComplexitySummary(
                maintainability_index=0.0,
                mi_rank="F",
            )

        functions: List[FunctionComplexity] = []
        for block in blocks:
            functions.append(
                FunctionComplexity(
                    name=block.name,
                    line_start=block.lineno,
                    line_end=block.endline,
                    complexity=int(block.complexity),
                    rank=cc_rank(block.complexity),
                )
            )

        avg_cc = (
            round(sum(f.complexity for f in functions) / len(functions), 2)
            if functions
            else 0.0
        )
        max_cc = max((f.complexity for f in functions), default=0)

        return ComplexitySummary(
            maintainability_index=round(mi_score, 2),
            mi_rank=mi_rank(mi_score),
            loc=raw.loc,
            lloc=raw.lloc,
            sloc=raw.sloc,
            comments=raw.comments,
            average_complexity=avg_cc,
            max_complexity=max_cc,
            functions=functions,
        )
