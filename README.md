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

## Feature Status (M1–M6, G1–G2, Bonus)

| ID | Requirement | Status | Where / Proof |
|---|---|---|---|
| **M1** | Discovery note (`docs/discovery.md`) | Done | [docs/discovery.md](docs/discovery.md) — users, current process, metrics, scope/non-scope, risks, sandbox findings |
| **M2** | TMS integration (retries, backoff, rate limit, pagination, idempotency) | Done & verified live | [ndr/tms.py](ndr/tms.py) — `28 req/min` throttle, `Retry-After` on `429`, backoff on `5xx`, `next_page` pagination, `Idempotency-Key` |
| **M3** | Conversation agent (5 reasons, multilingual, confirm, 1 reminder, abuse/refusal) | Done (`300/300`) | [ndr/engine.py](ndr/engine.py), [ndr/nlu.py](ndr/nlu.py), [ndr/i18n.py](ndr/i18n.py) — English, Hinglish, Hindi, Tamil |
| **M4** | Write-back & per-shipment timeline | Done & verified live | `Engine.do()` + `verify_ok()` re-reads `GET /v1/shipments/{awb}`; full audit trail in `shipment_events` |
| **M5** | Ops console (filters, chat view, human takeover, metrics) | Done & live | [static/index.html](static/index.html), [ndr/server.py](ndr/server.py) — Bearer-authenticated `/api/*` |
| **M6** | Safety (PII masking, no false promises, `STOP` opt-out) | Done & verified | SHA-256 hashed `customer_ref`, discount/refund guardrails, cross-AWB `opt_outs` suppression |
| **G1** | 300-sample eval harness & ₹ cost per rescued | Done | [eval_harness.py](eval_harness.py) (**300/300 = 100.0%**); `est_cost_per_rescued_inr` in `/api/analytics/overview` |
| **G2** | Per-brand config (languages, allowed actions) | Done | `BRANDS` / `brand_cfg()` in [ndr/config.py](ndr/config.py), enforced in `Engine.validate()` |
| **Bonus** | Pincode serviceability check + Hindi & Tamil script replies | Done & verified live | `GET /v1/pincodes/{pin}` in [ndr/tms.py](ndr/tms.py); native Hindi & Tamil templates in [ndr/i18n.py](ndr/i18n.py) |

## Design & Documentation

Rules/LLM only propose intent; the backend validates, executes with an `Idempotency-Key`, re-reads the TMS (`GET /v1/shipments/{awb}`), and only then confirms to the customer.

- [ARCHITECTURE.md](ARCHITECTURE.md) — system flow, state machine, modules, security & reliability
- [docs/discovery.md](docs/discovery.md) — live Dellivery sandbox contract findings & edge cases
- [AI_USAGE_LOG.md](AI_USAGE_LOG.md) — AI assistance log
