"""SQLite persistence: runs, answers, and an append-only review audit trail.

The Answer payload is stored as JSON (schema owned by models.py) with the columns
needed for filtering broken out. Production path: Postgres, same shape.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from .models import Answer, ReviewStatus

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY, filename TEXT, created_at TEXT, status TEXT,
  duration_ms INTEGER, original_xlsx BLOB,
  question_col TEXT, section_col TEXT, id_col TEXT
);
CREATE TABLE IF NOT EXISTS answers (
  answer_id TEXT PRIMARY KEY, run_id TEXT REFERENCES runs(run_id),
  route TEXT, status TEXT, payload TEXT
);
CREATE INDEX IF NOT EXISTS idx_answers_run ON answers(run_id);
CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT, answer_id TEXT REFERENCES answers(answer_id),
  action TEXT, edited_text TEXT, reviewer TEXT, at TEXT
);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path | str):
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)

    # -- runs ---------------------------------------------------------------
    def create_run(self, filename: str, original: bytes | None, cols: tuple[str, str, str]) -> str:
        run_id = f"r_{uuid.uuid4().hex[:8]}"
        self._conn.execute(
            "INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?)",
            (run_id, filename, _now(), "running", None, original, *cols),
        )
        self._conn.commit()
        return run_id

    def finish_run(
        self, run_id: str, answers: list[Answer], duration_ms: int, status: str = "done"
    ) -> None:
        with self._conn:
            for a in answers:
                self._conn.execute(
                    "INSERT INTO answers VALUES (?,?,?,?,?)",
                    (a.answer_id, run_id, a.route.value, a.status.value, a.model_dump_json()),
                )
            self._conn.execute(
                "UPDATE runs SET status=?, duration_ms=? WHERE run_id=?",
                (status, duration_ms, run_id),
            )

    def get_run(self, run_id: str) -> dict | None:
        row = self._conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        return self._run_summary(row) if row else None

    def list_runs(self) -> list[dict]:
        rows = self._conn.execute("SELECT * FROM runs ORDER BY created_at DESC").fetchall()
        return [self._run_summary(r) for r in rows]

    def _run_summary(self, row: sqlite3.Row) -> dict:
        counts = {"total": 0, "auto_answered": 0, "needs_review": 0, "abstained": 0}
        review = {"pending": 0, "approved": 0, "edited": 0, "rejected": 0}
        for r in self._conn.execute(
            "SELECT route, status, COUNT(*) n FROM answers WHERE run_id=? GROUP BY route, status",
            (row["run_id"],),
        ):
            counts[r["route"]] += r["n"]
            counts["total"] += r["n"]
            review[r["status"]] += r["n"]
        return {
            "run_id": row["run_id"],
            "filename": row["filename"],
            "created_at": row["created_at"],
            "status": row["status"],
            "duration_ms": row["duration_ms"],
            "counts": counts,
            "review": review,
        }

    def run_original(self, run_id: str) -> tuple[bytes | None, tuple[str, str, str]]:
        row = self._conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
        if not row:
            raise KeyError(run_id)
        return row["original_xlsx"], (row["question_col"], row["section_col"], row["id_col"])

    # -- answers ------------------------------------------------------------
    def answers_for(
        self, run_id: str, *, route: str | None = None, status: str | None = None
    ) -> list[Answer]:
        sql, params = "SELECT payload FROM answers WHERE run_id=?", [run_id]
        if route:
            sql += " AND route=?"
            params.append(route)
        if status:
            sql += " AND status=?"
            params.append(status)
        return [Answer.model_validate_json(r["payload"]) for r in self._conn.execute(sql, params)]

    def get_answer(self, answer_id: str) -> Answer | None:
        row = self._conn.execute(
            "SELECT payload FROM answers WHERE answer_id=?", (answer_id,)
        ).fetchone()
        return Answer.model_validate_json(row["payload"]) if row else None

    def review(
        self,
        answer_id: str,
        action: str,
        *,
        edited_text: str | None = None,
        reviewer: str | None = None,
    ) -> Answer:
        a = self.get_answer(answer_id)
        if not a:
            raise KeyError(answer_id)
        status = {
            "approve": ReviewStatus.APPROVED,
            "edit": ReviewStatus.EDITED,
            "reject": ReviewStatus.REJECTED,
        }[action]
        a.status = status
        a.reviewer = reviewer
        a.reviewed_at = _now()
        if action == "edit":
            if not edited_text:
                raise ValueError("edited_text required for edit")
            a.final_text = edited_text
        elif action == "approve":
            a.final_text = a.draft
        with self._conn:
            self._conn.execute(
                "UPDATE answers SET status=?, payload=? WHERE answer_id=?",
                (status.value, a.model_dump_json(), answer_id),
            )
            self._conn.execute(
                "INSERT INTO reviews (answer_id, action, edited_text, reviewer, at) "
                "VALUES (?,?,?,?,?)",
                (answer_id, action, edited_text, reviewer, _now()),
            )
        return a

    # -- metrics ------------------------------------------------------------
    def metrics(self) -> dict:
        runs = self.list_runs()
        routing = {"auto_answered": 0, "needs_review": 0, "abstained": 0}
        review = {"pending": 0, "approved": 0, "edited": 0, "rejected": 0}
        total = 0
        for r in runs:
            for k in routing:
                routing[k] += r["counts"][k]
            for k in review:
                review[k] += r["review"][k]
            total += r["counts"]["total"]
        return {
            "runs_total": len(runs),
            "questions_total": total,
            "routing": routing,
            "review_progress": review,
            "per_run": [
                {k: r[k] for k in ("run_id", "filename", "created_at", "counts")} for r in runs
            ],
        }
