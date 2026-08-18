# API Contract (v1) — pinned for frontend/backend parallel build

Base: same origin. All JSON unless noted. Static UI served at `/`.

## GET /api/health
→ `{"status":"ok","provider":"offline"|"claude"}`

## POST /api/runs
Start a questionnaire run.
- multipart/form-data: `file` (.xlsx), optional `question_col` (default "Question"), `section_col` (default "Section"), `id_col` (default "Qnum")
- OR JSON body: `{"use_sample": true}` → runs the bundled sample questionnaire.
→ `202 {"run_id": "r_ab12cd34", "status": "running"}`  (processing is synchronous-fast for demo; status may already be "done")

## GET /api/runs
→ `[{"run_id","filename","created_at","status":"running"|"done"|"error","counts":{"total":40,"auto_answered":21,"needs_review":11,"abstained":8},"review":{"pending":9,"approved":7,"edited":2,"rejected":1}}]` (newest first)

## GET /api/runs/{run_id}
→ same object as list entry plus `"duration_ms"`.

## GET /api/runs/{run_id}/answers?route=&status=
Optional filters: `route` = auto_answered|needs_review|abstained; `status` = pending|approved|edited|rejected.
→ `[{
  "answer_id":"a_1f2e3d4c","question_id":"HLQ-07","section":"Data Protection",
  "question":"Is data encrypted at rest?",
  "draft":"Yes. ... [C1][C2]",
  "citations":[{"marker":"C1","chunk_id":"enc-policy::3","doc_id":"enc-policy","doc_title":"Encryption Policy","quote":"...","score":0.83}],
  "confidence":0.86,"route":"auto_answered",
  "abstain_reason":null|"No policy coverage found for ...; needed evidence: ...",
  "status":"pending","final_text":null,"reviewer":null,"reviewed_at":null
}]`

## POST /api/answers/{answer_id}/review
`{"action":"approve"|"edit"|"reject","edited_text":"...","reviewer":"name"}` (`edited_text` required for edit)
→ updated answer object (as above).

## GET /api/runs/{run_id}/export
→ .xlsx download (`Content-Disposition: attachment`). Answers written into the original workbook; a `Provenance` sheet is appended.

## GET /api/metrics
Dashboard payload:
`{"runs_total":3,"questions_total":120,
  "routing":{"auto_answered":63,"needs_review":33,"abstained":24},
  "review_progress":{"pending":12,"approved":40,"edited":9,"rejected":6},
  "per_run":[{"run_id","filename","created_at","counts":{...}}],
  "evals": null | {"ran_at":"...","recall_at_5":0.92,"mrr":0.81,"faithfulness":0.97,
                   "abstention_precision":0.86,"abstention_recall":0.92,
                   "gates_passed":true,"history":[{"ran_at","recall_at_5","abstention_recall","faithfulness"}]}}
