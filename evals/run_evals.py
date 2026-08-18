"""Eval harness: runs the golden set through the live pipeline and gates on
evals/thresholds.yaml. Exit code 1 on any regression — wired into CI.

Headline metric: abstention recall. A questionnaire system that guesses
confidently on uncovered topics is worse than useless in a regulated setting.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from medsec.config import load_config
from medsec.models import Question, Route
from medsec.pipeline import Pipeline

RESULTS = REPO / "evals" / "results"


def main() -> int:
    golden = yaml.safe_load((REPO / "data/golden/golden_set.yaml").read_text())["questions"]
    cfg = load_config()
    cfg["provider"] = "offline"  # evals are deterministic; provider quality evals are separate
    pipe = Pipeline(REPO / "data/corpus", cfg)

    recalls, rranks, supports = [], [], []
    route_hits = 0
    abst_tp = abst_fp = abst_fn = 0
    t0 = time.perf_counter()

    for g in golden:
        a = pipe.answer(Question(question_id=g["id"], text=g["question"]))
        expected_route = g["expected_route"]
        predicted_abstain = a.route == Route.ABSTAIN
        expected_abstain = expected_route == "abstained"

        if a.route.value == expected_route:
            route_hits += 1
        if predicted_abstain and expected_abstain:
            abst_tp += 1
        elif predicted_abstain and not expected_abstain:
            abst_fp += 1
        elif expected_abstain and not predicted_abstain:
            abst_fn += 1

        exp_docs = g.get("expected_doc_ids") or []
        if exp_docs:
            got = a.retrieved_doc_ids[:5]
            recalls.append(sum(1 for d in exp_docs if d in got) / len(exp_docs))
            rank = next((i + 1 for i, d in enumerate(got) if d in exp_docs), None)
            rranks.append(1.0 / rank if rank else 0.0)
        if not predicted_abstain and a.claims:
            supports.append(sum(c.support for c in a.claims) / len(a.claims))

    n = len(golden)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    metrics = {
        "ran_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "n_questions": n,
        "recall_at_5": round(sum(recalls) / len(recalls), 4) if recalls else 0.0,
        "mrr": round(sum(rranks) / len(rranks), 4) if rranks else 0.0,
        "faithfulness": round(sum(supports) / len(supports), 4) if supports else 0.0,
        "abstention_precision": round(abst_tp / (abst_tp + abst_fp), 4)
        if (abst_tp + abst_fp)
        else 1.0,
        "abstention_recall": round(abst_tp / (abst_tp + abst_fn), 4)
        if (abst_tp + abst_fn)
        else 1.0,
        "route_accuracy": round(route_hits / n, 4),
        "latency_ms_total": elapsed_ms,
        "latency_ms_per_q": round(elapsed_ms / n, 1),
    }

    thresholds = yaml.safe_load((REPO / "evals/thresholds.yaml").read_text())
    failures = [
        f"  {k}: {metrics[k]:.3f} < floor {v:.3f}"
        for k, v in thresholds.items()
        if metrics.get(k, 0.0) < v
    ]
    metrics["gates_passed"] = not failures

    RESULTS.mkdir(exist_ok=True)
    history_path = RESULTS / "history.jsonl"
    with open(history_path, "a") as f:
        f.write(
            json.dumps(
                {
                    k: metrics[k]
                    for k in (
                        "ran_at",
                        "recall_at_5",
                        "mrr",
                        "faithfulness",
                        "abstention_precision",
                        "abstention_recall",
                        "gates_passed",
                    )
                }
            )
            + "\n"
        )
    history = [json.loads(line) for line in history_path.read_text().splitlines()][-20:]
    (RESULTS / "latest.json").write_text(json.dumps({**metrics, "history": history}, indent=2))

    print("── eval results ──")
    for k, v in metrics.items():
        if k != "history":
            print(f"  {k}: {v}")
    if failures:
        print("\nGATE FAILURES:")
        print("\n".join(failures))
        return 1
    print("\nall gates passed ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())
