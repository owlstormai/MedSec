import importlib
import io

from openpyxl import Workbook


def _client(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDSEC_DB", str(tmp_path / "test.db"))
    import medsec.api as api

    importlib.reload(api)
    # point the API's pipeline at the tiny fixture corpus for speed
    from pathlib import Path

    from medsec.config import load_config
    from medsec.pipeline import Pipeline

    cfg = load_config()
    cfg["provider"] = "offline"
    api._pipeline = Pipeline(Path(__file__).parent / "fixtures" / "corpus", cfg)
    from fastapi.testclient import TestClient

    return TestClient(api.app)


def _xlsx():
    wb = Workbook()
    ws = wb.active
    ws.append(["Section", "Qnum", "Question", "Vendor Answer", "Comments"])
    ws.append(["Crypto", "Q-1", "Is data encrypted at rest?", "", ""])
    ws.append(["Gaps", "Q-2", "Do you carry cyber insurance?", "", ""])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_full_api_flow(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    assert c.get("/api/health").json()["status"] == "ok"

    r = c.post(
        "/api/runs",
        files={
            "file": (
                "q.xlsx",
                _xlsx(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert r.status_code == 202, r.text
    run_id = r.json()["run_id"]

    runs = c.get("/api/runs").json()
    assert runs[0]["run_id"] == run_id and runs[0]["counts"]["total"] == 2

    answers = c.get(f"/api/runs/{run_id}/answers").json()
    assert len(answers) == 2
    abstained = [a for a in answers if a["route"] == "abstained"]
    assert abstained and abstained[0]["abstain_reason"]

    target = next(a for a in answers if a["route"] != "abstained")
    rev = c.post(
        f"/api/answers/{target['answer_id']}/review",
        json={"action": "edit", "edited_text": "Reviewed text.", "reviewer": "qa"},
    )
    assert rev.status_code == 200 and rev.json()["status"] == "edited"

    exp = c.get(f"/api/runs/{run_id}/export")
    assert exp.status_code == 200
    assert exp.headers["content-type"].startswith("application/vnd.openxmlformats")

    m = c.get("/api/metrics").json()
    assert m["questions_total"] == 2 and m["review_progress"]["edited"] == 1


def test_bad_upload_rejected(tmp_path, monkeypatch):
    c = _client(tmp_path, monkeypatch)
    r = c.post("/api/runs", json={})
    assert r.status_code == 422
