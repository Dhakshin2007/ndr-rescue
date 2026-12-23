# Dellivery NDR Rescue (zero-dependency Python build)

Run locally against the bundled mock TMS:

    python mock_tms.py &                       # port 9100, key "test-key"
    OPS_TOKEN=secret python -m ndr.server       # port 8000

Open http://localhost:8000/ (ops console, token = OPS_TOKEN) and /chat.html (customer chat; try AWB DLV000020).

Tests: `pip install pytest && python -m pytest -q tests`

Real sandbox: set TMS_BASE_URL / TMS_API_KEY, then edit `ROUTES`, `normalize()` and `verify_ok()` in ndr/tms.py to match the sandbox docs.

Eval endpoints: POST /api/eval/conversations, POST /api/eval/conversations/{id}/messages (toggle: EVAL_ENDPOINTS_ENABLED).

Design: rules/LLM only propose intent; the backend validates, executes with an Idempotency-Key, re-reads the TMS and only then tells the customer it is done.

TODO: 300-sample evaluation harness, ARCHITECTURE.md, docs/discovery.md, AI usage log, deployment.
