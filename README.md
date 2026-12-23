# Dellivery NDR Rescue (zero-dependency Python build)

Automated NDR resolution service with backend validation, idempotent TMS execution, post-write verification, multilingual chat (`en`, `hi`, `hing`, `ta`), ops console, and eval API.

## Run against the real Dellivery sandbox (Windows PowerShell)

```powershell
$env:TMS_BASE_URL = "https://d2fx6o52qv8n2b.cloudfront.net"
$env:TMS_API_KEY  = "<your sandbox api key>"
$env:OPS_TOKEN    = "secret"
$env:DB_PATH      = "sandbox.db"
python -m ndr.server
```

Create a sandbox tenant key if needed:
```powershell
curl.exe -X POST "https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants" `
  -H "Content-Type: application/json" `
  -d '{"name":"my-team"}'
```

## Run locally against the bundled mock TMS

```powershell
# Terminal 1
python mock_tms.py                     # port 9100, key "test-key"

# Terminal 2
$env:TMS_STYLE = "mock"
$env:OPS_TOKEN = "secret"
python -m ndr.server                   # port 8000
```

Open:
- Ops console: `http://localhost:8000/` (token = `OPS_TOKEN`)
- Customer chat: `http://localhost:8000/chat.html` (try `DLV000020` on mock, or any open sandbox AWB)

## Tests

```powershell
python -m pytest -q tests
```

## Eval endpoints

- `POST /api/eval/conversations` — `{"awb": "...", "tms_api_key": "..."}`
- `POST /api/eval/conversations/{id}/messages` — `{"text": "..."}`
- Toggle with `EVAL_ENDPOINTS_ENABLED=true|false`.

## Design & Documentation

Rules/LLM only propose intent; the backend validates, executes with an `Idempotency-Key`, re-reads the TMS (`GET /v1/shipments/{awb}`), and only then confirms to the customer.

- [ARCHITECTURE.md](ARCHITECTURE.md) — system flow, state machine, modules, security & reliability
- [docs/discovery.md](docs/discovery.md) — live Dellivery sandbox contract findings & edge cases
- [AI_USAGE_LOG.md](AI_USAGE_LOG.md) — AI assistance log
