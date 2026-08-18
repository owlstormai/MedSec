"""CLI batch runner — the Phase-1 deliverable: cited answers from the terminal."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import REPO_ROOT
from .models import Route
from .pipeline import Pipeline
from .xlsx_io import export_workbook, read_questionnaire

ROUTE_ICON = {Route.AUTO: "✓", Route.REVIEW: "◑", Route.ABSTAIN: "✗"}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="medsec", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    runp = sub.add_parser("run", help="answer a questionnaire workbook")
    runp.add_argument(
        "xlsx", nargs="?", default=str(REPO_ROOT / "data/questionnaires/sample_hecvat.xlsx")
    )
    runp.add_argument("--out", default=None, help="path for the answered workbook")
    runp.add_argument("--corpus", default=str(REPO_ROOT / "data/corpus"))
    sub.add_parser("serve", help="start the API + web UI")
    args = p.parse_args(argv)

    if args.cmd == "serve":
        import uvicorn

        uvicorn.run("medsec.api:app", host="127.0.0.1", port=8077)
        return 0

    data = Path(args.xlsx).read_bytes()
    questions = read_questionnaire(data)
    pipe = Pipeline(Path(args.corpus))
    print(f"provider={pipe.provider}  questions={len(questions)}\n")
    answers, ms = pipe.run(questions)
    for a in answers:
        icon = ROUTE_ICON[a.route]
        print(f"{icon} [{a.question_id}] ({a.route.value}, conf {a.confidence:.2f}) {a.question}")
        if a.route == Route.ABSTAIN:
            print(f"    ↳ {a.abstain_reason}")
        else:
            print(f"    ↳ {a.draft}")
            for c in a.citations:
                print(f"      [{c.marker}] {c.doc_title} — {c.chunk_id}")
        print()
    counts = {r: sum(1 for a in answers if a.route == r) for r in Route}
    print(
        f"—— {len(answers)} questions in {ms} ms · "
        f"auto {counts[Route.AUTO]} · review {counts[Route.REVIEW]} · abstain {counts[Route.ABSTAIN]}"
    )
    out = (
        Path(args.out)
        if args.out
        else Path(args.xlsx).with_name("answered_" + Path(args.xlsx).name)
    )
    out.write_bytes(export_workbook(data, answers))
    print(f"exported → {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
