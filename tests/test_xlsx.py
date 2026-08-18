import io

from openpyxl import Workbook, load_workbook

from medsec.models import Question
from medsec.xlsx_io import export_workbook, read_questionnaire


def _workbook_bytes():
    wb = Workbook()
    ws = wb.active
    ws.append(["Section", "Qnum", "Question", "Vendor Answer", "Comments"])
    ws.append(["Crypto", "Q-1", "Is data encrypted at rest?", "", ""])
    ws.append(["Access", "Q-2", "Is MFA required for all staff?", "", ""])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_roundtrip_preserves_structure_and_adds_provenance(pipeline):
    data = _workbook_bytes()
    questions = read_questionnaire(data)
    assert [q.question_id for q in questions] == ["Q-1", "Q-2"]
    answers, _ = pipeline.run(questions)
    out = export_workbook(data, answers)
    wb = load_workbook(io.BytesIO(out))
    assert wb.worksheets[0].title != "Provenance"
    assert "Provenance" in wb.sheetnames
    ws = wb.worksheets[0]
    header = [c.value for c in ws[1]]
    assert header[:5] == ["Section", "Qnum", "Question", "Vendor Answer", "Comments"]
    filled = ws.cell(row=2, column=header.index("Vendor Answer") + 1).value
    assert filled and "AES-256" in filled


def test_missing_question_column_raises(pipeline):
    wb = Workbook()
    wb.active.append(["Nope"])
    buf = io.BytesIO()
    wb.save(buf)
    try:
        read_questionnaire(buf.getvalue())
        assert False, "should have raised"
    except ValueError as e:
        assert "Question" in str(e)
