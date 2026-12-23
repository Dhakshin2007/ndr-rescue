# AI Usage Log

Record of AI assistance used while building, adapting, and verifying `ndr-rescue`.

| Date | Tool | Task | Outcome / Verification |
|---|---|---|---|
| 2026-12-23 | Antigravity (Gemini) | Diagnosed why `mock_tms.py` appeared blank and why WSL `curl` failed against Windows `localhost`. | Confirmed `mock_tms.py` silences logs by design; verified both ports (`9100`, `8000`) from Windows PowerShell (`curl.exe`). |
| 2026-12-23 | Antigravity (Gemini) | Probed live Dellivery sandbox (`https://d2fx6o52qv8n2b.cloudfront.net/`), created test tenant `t1c9e1982`, and mapped all read/write contracts. | Updated `ndr/tms.py`, `ndr/engine.py`, and `tests/test_e2e.py` while keeping mock compatibility (`TMS_STYLE=mock`). Verified `19/19` pytest tests pass. |
| 2026-12-23 | Antigravity (Gemini) | Executed live end-to-end verification against 9 fresh sandbox NDRs covering all 5 reasons, `STOP`, Sunday/unserviceable rejection, and simulated lost-response retry + `Idempotency-Key` replay. | Verified all writes directly via `GET /v1/shipments/{awb}` and confirmed single `REATTEMPT_SCHEDULED` event on idempotent replay. |
| 2026-12-23 | Antigravity (Gemini) | Diagnosed `poll error TMSRejected` when starting against sandbox without `TMS_API_KEY`; explained SQLite rollback journal (`sandbox.db-journal`) and `ingest()` paging delay. | Verified live sandbox reads & `verify_ok()` checks pass when `TMS_API_KEY` is set. |
| 2026-12-23 | Antigravity (Gemini) | Updated `.gitignore` for SQLite journal/WAL files and local registration assets; drafted `ARCHITECTURE.md`, `docs/discovery.md`, `AI_USAGE_LOG.md`, and updated `README.md`. | `git status` clean of stray files; docs match actual codebase and sandbox behavior. |
| 2026-12-23 | Antigravity (Gemini) | Built `eval_harness.py` and ran the 300-sample `sample_conversations.jsonl` dataset; fixed multilingual NLU/ordering gaps in `ndr/nlu.py` and `ndr/engine.py`. | Accuracy improved from `205/300 (68.3%)` → `295/300 (98.3%)` → **`300/300 (100.0%)`** across all 9 actions and 4 languages; `19/19` pytest tests passing. |
