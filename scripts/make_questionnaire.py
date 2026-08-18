#!/usr/bin/env python3
"""Generate data/questionnaires/sample_hecvat.xlsx from the golden set.

Deterministic (no randomness): pulls a fixed, hand-picked subset of 40
questions from data/golden/golden_set.yaml — all 12 abstained, all 14
needs_review, and the first 14 auto_answered (G-001..G-014) — so the sample
questionnaire spans all three routing outcomes. Golden ids are preserved in
the Qnum column so downstream eval tooling can join back to the golden set.

Run from the repo root:
    .venv/bin/python scripts/make_questionnaire.py
"""
from __future__ import annotations

from pathlib import Path

import yaml
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.worksheet import Worksheet

REPO_ROOT = Path(__file__).resolve().parent.parent
GOLDEN_PATH = REPO_ROOT / "data" / "golden" / "golden_set.yaml"
OUT_PATH = REPO_ROOT / "data" / "questionnaires" / "sample_hecvat.xlsx"

HEADERS = ["Section", "Qnum", "Question", "Vendor Answer", "Comments"]

# Maps a golden question's primary control_family (derived from its first
# expected_doc_id) to a human-readable HECVAT-style section heading.
FAMILY_SECTION = {
    "cryptography": "Data Security & Encryption",
    "access-control": "Identity & Access Management",
    "incident-response": "Incident Response",
    "business-continuity": "Business Continuity & Disaster Recovery",
    "hr-security": "Human Resources Security",
    "sdlc": "Application & Software Security",
    "vendor-management": "Third-Party & Vendor Risk Management",
    "logging-monitoring": "Logging & Monitoring",
    "data-governance": "Data Governance & Privacy",
    "compliance": "Compliance & Certifications",
    "physical": "Physical & Environmental Security",
}

# For abstained questions (expected_doc_ids is empty by design), section is
# assigned explicitly by golden id since there is no doc to derive it from.
ABSTAIN_SECTION = {
    "G-049": "Compliance & Certifications",
    "G-050": "Compliance & Certifications",
    "G-051": "Data Governance & Privacy",
    "G-052": "Data Governance & Privacy",
    "G-053": "Compliance & Certifications",
    "G-054": "Compliance & Certifications",
    "G-055": "Application & Software Security",
    "G-056": "Application & Software Security",
    "G-057": "Infrastructure & Hosting",
    "G-058": "Data Security & Encryption",
    "G-059": "Compliance & Certifications",
    "G-060": "Compliance & Certifications",
}

# Fixed, deterministic selection of 40 golden ids spanning all three routes:
# all 12 abstained + all 14 needs_review + first 14 auto_answered.
SELECTED_IDS = (
    [f"G-{n:03d}" for n in range(1, 15)]      # G-001..G-014 (auto_answered)
    + [f"G-{n:03d}" for n in range(35, 49)]   # G-035..G-048 (needs_review)
    + [f"G-{n:03d}" for n in range(49, 61)]   # G-049..G-060 (abstained)
)


def _load_golden() -> dict[str, dict]:
    data = yaml.safe_load(GOLDEN_PATH.read_text())
    return {q["id"]: q for q in data["questions"]}


def _section_for(q: dict) -> str:
    if q["expected_route"] == "abstained":
        return ABSTAIN_SECTION.get(q["id"], "General")
    doc_family_lookup = _CONTROL_FAMILY_BY_DOC
    for doc_id in q["expected_doc_ids"]:
        family = doc_family_lookup.get(doc_id)
        if family:
            return FAMILY_SECTION.get(family, "General")
    return "General"


def _load_control_families() -> dict[str, str]:
    """doc_id -> control_family, read from the corpus frontmatter."""
    out: dict[str, str] = {}
    for path in sorted((REPO_ROOT / "data" / "corpus").glob("*.md")):
        text = path.read_text()
        end = text.index("\n---\n", 4)
        fm = yaml.safe_load(text[4:end])
        out[fm["doc_id"]] = fm["control_family"]
    return out


_CONTROL_FAMILY_BY_DOC = _load_control_families()


def build_workbook() -> Workbook:
    golden = _load_golden()
    missing = [gid for gid in SELECTED_IDS if gid not in golden]
    if missing:
        raise ValueError(f"golden set is missing expected ids: {missing}")
    if len(SELECTED_IDS) != 40:
        raise ValueError(f"expected exactly 40 selected ids, got {len(SELECTED_IDS)}")

    wb = Workbook()
    ws: Worksheet = wb.active
    ws.title = "Questionnaire"

    for col, name in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col, value=name)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(vertical="center")
    ws.freeze_panes = "A2"

    for row_idx, gid in enumerate(SELECTED_IDS, start=2):
        q = golden[gid]
        section = _section_for(q)
        ws.cell(row=row_idx, column=1, value=section)
        ws.cell(row=row_idx, column=2, value=gid)
        ws.cell(row=row_idx, column=3, value=q["question"])
        ws.cell(row=row_idx, column=4, value=None)   # Vendor Answer: filled by the pipeline
        ws.cell(row=row_idx, column=5, value=None)   # Comments: filled by the pipeline
        for col in range(1, 6):
            ws.cell(row=row_idx, column=col).alignment = Alignment(
                vertical="top", wrap_text=(col == 3)
            )

    widths = {"A": 32, "B": 10, "C": 70, "D": 40, "E": 40}
    for letter, width in widths.items():
        ws.column_dimensions[letter].width = width

    return wb


def main() -> None:
    wb = build_workbook()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT_PATH)
    print(f"wrote {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
