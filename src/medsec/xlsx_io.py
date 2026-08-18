"""Questionnaire intake and export. The export writes answers back into the
uploaded workbook (structure preserved) and appends a Provenance sheet with the
full citation/audit trail — the artifact a customer's GRC team actually receives."""

from __future__ import annotations

import io
from datetime import UTC, datetime

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font

from .models import Answer, Question, ReviewStatus, Route


def read_questionnaire(
    data: bytes,
    *,
    question_col: str = "Question",
    section_col: str = "Section",
    id_col: str = "Qnum",
) -> list[Question]:
    wb = load_workbook(io.BytesIO(data), read_only=True)
    ws = wb.worksheets[0]
    rows = ws.iter_rows(values_only=True)
    header = [str(h).strip() if h else "" for h in next(rows)]
    try:
        qi = header.index(question_col)
    except ValueError as e:
        raise ValueError(f"column '{question_col}' not found; header is {header}") from e
    si = header.index(section_col) if section_col in header else None
    ii = header.index(id_col) if id_col in header else None
    out: list[Question] = []
    for n, row in enumerate(rows, start=2):
        text = row[qi] if qi < len(row) else None
        if not text or not str(text).strip():
            continue
        out.append(
            Question(
                question_id=str(row[ii]).strip() if ii is not None and row[ii] else f"Q{n - 1}",
                section=str(row[si]).strip() if si is not None and row[si] else "",
                text=str(text).strip(),
            )
        )
    if not out:
        raise ValueError("no questions found in workbook")
    return out


_ROUTE_LABEL = {
    Route.AUTO: "Auto-answered",
    Route.REVIEW: "Needs review",
    Route.ABSTAIN: "Abstained",
}


def export_workbook(
    original: bytes | None,
    answers: list[Answer],
    *,
    question_col: str = "Question",
    answer_col: str = "Vendor Answer",
    comment_col: str = "Comments",
) -> bytes:
    """Fill answers into the original workbook; append a Provenance sheet."""
    if original:
        wb = load_workbook(io.BytesIO(original))
        ws = wb.worksheets[0]
        header = {str(c.value).strip(): c.column for c in ws[1] if c.value}
        q_col = header.get(question_col)
        a_col = header.get(answer_col) or ws.max_column + 1
        c_col = header.get(comment_col) or a_col + 1
        if answer_col not in header:
            ws.cell(row=1, column=a_col, value=answer_col).font = Font(bold=True)
        if comment_col not in header:
            ws.cell(row=1, column=c_col, value=comment_col).font = Font(bold=True)
        by_question = {a.question: a for a in answers}
        by_id = {a.question_id: a for a in answers}
        for row in ws.iter_rows(min_row=2):
            key_cell = row[q_col - 1] if q_col else None
            ans = (
                by_question.get(str(key_cell.value).strip())
                if key_cell and key_cell.value
                else None
            )
            if ans is None and row[0].value:
                ans = by_id.get(str(row[0].value).strip()) or by_id.get(
                    str(row[1].value).strip() if len(row) > 1 and row[1].value else ""
                )
            if not ans:
                continue
            ws.cell(row=key_cell.row, column=a_col, value=_final_text(ans))
            ws.cell(row=key_cell.row, column=c_col, value=_comment(ans))
    else:
        wb = Workbook()
        ws = wb.active
        ws.title = "Questionnaire"
        for col, name in enumerate(
            ["Section", "Qnum", "Question", answer_col, comment_col], start=1
        ):
            ws.cell(row=1, column=col, value=name).font = Font(bold=True)
        for r, a in enumerate(answers, start=2):
            for col, val in enumerate(
                [a.section, a.question_id, a.question, _final_text(a), _comment(a)], start=1
            ):
                ws.cell(row=r, column=col, value=val)

    prov = wb.create_sheet("Provenance")
    headers = [
        "Question ID",
        "Route",
        "Review status",
        "Confidence",
        "Citations",
        "Abstain reason",
        "Reviewer",
        "Reviewed at",
    ]
    for col, name in enumerate(headers, start=1):
        cell = prov.cell(row=1, column=col, value=name)
        cell.font = Font(bold=True)
    for r, a in enumerate(answers, start=2):
        cites = "; ".join(f"{c.doc_title} ({c.chunk_id})" for c in a.citations)
        for col, val in enumerate(
            [
                a.question_id,
                _ROUTE_LABEL[a.route],
                a.status.value,
                a.confidence,
                cites,
                a.abstain_reason or "",
                a.reviewer or "",
                a.reviewed_at or "",
            ],
            start=1,
        ):
            prov.cell(row=r, column=col, value=val)
    prov.cell(
        row=len(answers) + 3,
        column=1,
        value=f"Generated by medsec on {datetime.now(UTC).isoformat(timespec='seconds')}",
    )
    for ws_ in (prov,):
        for col_cells in ws_.columns:
            width = min(60, max(12, max(len(str(c.value or "")) for c in col_cells) + 2))
            ws_.column_dimensions[col_cells[0].column_letter].width = width
            for c in col_cells:
                c.alignment = Alignment(vertical="top", wrap_text=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _final_text(a: Answer) -> str:
    if a.status == ReviewStatus.REJECTED:
        return ""
    if a.final_text:
        return a.final_text
    if a.route == Route.ABSTAIN:
        return ""
    return a.draft


def _comment(a: Answer) -> str:
    if a.route == Route.ABSTAIN:
        return f"ABSTAINED — {a.abstain_reason or 'no grounded evidence found'}"
    tail = f" | review: {a.status.value}" if a.status != ReviewStatus.PENDING else ""
    return f"Confidence {a.confidence:.2f}; {len(a.citations)} citation(s){tail}"
