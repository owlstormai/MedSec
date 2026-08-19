"""FastAPI service — implements docs/api-contract.md and serves the web UI."""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import REPO_ROOT, load_config, resolve_provider
from .models import Question
from .pipeline import Pipeline
from .storage import Store
from .xlsx_io import export_workbook, read_questionnaire


def _default_db() -> Path:
    # Serverless filesystems (VERCEL is set in that environment) are read-only
    # except /tmp — state there is per-instance and resets on cold start, which
    # is fine for the demo; production persistence is Postgres.
    if os.environ.get("VERCEL"):
        return Path("/tmp/medsec.db")
    return REPO_ROOT / "runs" / "medsec.db"


DB_PATH = Path(os.environ.get("MEDSEC_DB", _default_db()))
SAMPLE = REPO_ROOT / "data" / "questionnaires" / "sample_hecvat.xlsx"
EVAL_RESULTS = REPO_ROOT / "evals" / "results"

app = FastAPI(title="medsec", version="0.1.0")
_cfg = load_config()
_pipeline: Pipeline | None = None
_store: Store | None = None


def _pipe() -> Pipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = Pipeline(REPO_ROOT / "data" / "corpus", _cfg)
    return _pipeline


def _db() -> Store:
    global _store
    if _store is None:
        dsn = os.environ.get("DATABASE_URL")  # Neon via Vercel Marketplace
        if dsn:
            _store = Store(dsn)
        else:
            DB_PATH.parent.mkdir(parents=True, exist_ok=True)
            _store = Store(DB_PATH)
        _seed_demo(_store)
    return _store


def _seed_demo(store: Store) -> None:
    """On serverless, each instance starts with an empty per-instance /tmp
    database — seed the bundled sample run so visitors never land on an empty
    dashboard. Local runs keep their real history and are never seeded."""
    if not os.environ.get("VERCEL") or store.list_runs() or not SAMPLE.exists():
        return  # seed only an empty serverless store; persistent history wins
    data = SAMPLE.read_bytes()
    questions = read_questionnaire(data)
    run_id = store.create_run(SAMPLE.name, data, ("Question", "Section", "Qnum"))
    answers, ms = _pipe().run(questions)
    store.finish_run(run_id, answers, ms)


@app.get("/api/health")
def health():
    return {"status": "ok", "provider": resolve_provider(_cfg)}


@app.post("/api/runs", status_code=202)
async def create_run(
    request: Request,
    file: UploadFile | None = None,
    question_col: str = Form("Question"),
    section_col: str = Form("Section"),
    id_col: str = Form("Qnum"),
):
    if file is not None:
        data = await file.read()
        filename = file.filename or "questionnaire.xlsx"
    else:
        try:
            body = await request.json()
        except Exception:
            body = {}
        if not body.get("use_sample"):
            raise HTTPException(422, 'upload a file or pass {"use_sample": true}')
        if not SAMPLE.exists():
            raise HTTPException(503, "bundled sample questionnaire not present")
        data, filename = SAMPLE.read_bytes(), SAMPLE.name
    try:
        questions = read_questionnaire(
            data, question_col=question_col, section_col=section_col, id_col=id_col
        )
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    store = _db()
    run_id = store.create_run(filename, data, (question_col, section_col, id_col))
    try:
        answers, ms = _pipe().run([Question(**q.model_dump()) for q in questions])
        store.finish_run(run_id, answers, ms)
    except Exception as e:  # keep the run row; surface the failure
        store.finish_run(run_id, [], 0, status="error")
        raise HTTPException(500, f"run failed: {e}") from e
    return {"run_id": run_id, "status": "done"}


@app.get("/api/runs")
def list_runs():
    return _db().list_runs()


@app.get("/api/runs/{run_id}")
def get_run(run_id: str):
    run = _db().get_run(run_id)
    if not run:
        raise HTTPException(404, "run not found")
    return run


@app.get("/api/runs/{run_id}/answers")
def run_answers(run_id: str, route: str | None = None, status: str | None = None):
    if not _db().get_run(run_id):
        raise HTTPException(404, "run not found")
    return [
        a.model_dump(exclude={"claims", "retrieved_doc_ids"})
        for a in _db().answers_for(run_id, route=route, status=status)
    ]


class ReviewBody(BaseModel):
    action: str
    edited_text: str | None = None
    reviewer: str | None = None


@app.post("/api/answers/{answer_id}/review")
def review(answer_id: str, body: ReviewBody):
    if body.action not in ("approve", "edit", "reject"):
        raise HTTPException(422, "action must be approve|edit|reject")
    try:
        a = _db().review(
            answer_id, body.action, edited_text=body.edited_text, reviewer=body.reviewer
        )
    except KeyError as e:
        raise HTTPException(404, "answer not found") from e
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    return a.model_dump(exclude={"claims", "retrieved_doc_ids"})


@app.get("/api/runs/{run_id}/export")
def export(run_id: str):
    try:
        original, _cols = _db().run_original(run_id)
    except KeyError as e:
        raise HTTPException(404, "run not found") from e
    data = export_workbook(original, _db().answers_for(run_id))
    return Response(
        data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="answered_{run_id}.xlsx"'},
    )


@app.get("/api/metrics")
def metrics():
    payload = _db().metrics()
    latest = EVAL_RESULTS / "latest.json"
    payload["evals"] = json.loads(latest.read_text()) if latest.exists() else None
    return payload


web_dir = REPO_ROOT / "web"
if web_dir.exists():
    app.mount("/", StaticFiles(directory=web_dir, html=True), name="web")
