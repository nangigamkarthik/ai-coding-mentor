"""Evaluate a fixed binary question for each labeled Python file."""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from ai.graph.nodes.aggregator import normalize_rule
from ai.graph.workflow import build_review_graph
from ai.langchain.models import get_chat_model
from ai.langchain.prompts.review_prompts import SYSTEM_TEMPLATE, HUMAN_TEMPLATE
from apps.api.app.schemas.reviews import VerificationStatus

DATA = Path(__file__).with_name("cases.json")


def evaluate(model: str | None = None) -> dict:
    graph = build_review_graph(get_chat_model(model_name=model) if model else None)
    counts = Counter()
    mismatches = []
    cases = json.loads(DATA.read_text(encoding="utf-8"))
    for case in cases:
        state = graph.invoke({"source_code": case["source"], "file_path": case["id"] + ".py"})
        counts["incomplete"] += state["status"] != "COMPLETED"
        findings = state["findings"]
        present = any(
            normalize_rule(f.source_rule) == case["rule"]
            and f.verification_status == VerificationStatus.CONFIRMED
            for f in findings
        )
        expected = case["expected"]
        counts[
            {(True, True): "tp", (False, False): "tn", (True, False): "fp", (False, True): "fn"}[
                present, expected
            ]
        ] += 1
        if present != expected:
            mismatches.append(case["id"])
        for run in state.get("agent_results", []):
            for claim in run["findings"]:
                counts["claims"] += 1
                supported = any(
                    normalize_rule(f.source_rule) == normalize_rule(claim.source_rule)
                    and f.line_start == claim.line_start
                    and f.file == claim.file
                    and f.verification_status == VerificationStatus.CONFIRMED
                    for f in findings
                )
                counts["unsupported"] += not supported

    def ratio(numerator, denominator):
        return numerator / denominator if denominator else None

    return {
        "model": model or "static-only",
        "cases": len(cases),
        "dataset_sha256": hashlib.sha256(DATA.read_bytes()).hexdigest(),
        "prompt_sha256": hashlib.sha256((SYSTEM_TEMPLATE + HUMAN_TEMPLATE).encode()).hexdigest(),
        "precision": ratio(counts["tp"], counts["tp"] + counts["fp"]),
        "recall": ratio(counts["tp"], counts["tp"] + counts["fn"]),
        "false_positive_rate": ratio(counts["fp"], counts["fp"] + counts["tn"]),
        "unsupported_claim_rate": ratio(counts["unsupported"], counts["claims"]),
        "counts": dict(counts),
        "mismatches": mismatches,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="Optional live model name. Uses the configured API key.")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.model), indent=2))
