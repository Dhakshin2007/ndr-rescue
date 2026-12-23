# Architecture — Dellivery NDR Rescue

Zero-dependency Python 3.12 service for resolving Non-Delivery Reports (NDRs) over chat while enforcing backend validation, idempotent TMS execution, and post-write verification.

## High-Level Flow

```mermaid
flowchart LR
    TMS["Dellivery TMS API<br/>(/v1/ndr, /v1/shipments, /v1/pincodes)"]
    Poll["Background Poller<br/>(Engine.ingest / Engine.tick)"]
    API["HTTP Server<br/>(ndr/server.py :8000)"]
    Chat["Customer Chat / Eval API<br/>(/chat.html, /api/eval/*)"]
    Ops["Ops Console<br/>(/, /api/*)"]
    Eng["Conversation Engine<br/>(ndr/engine.py)"]
    NLU["Rules NLU + Optional LLM<br/>(ndr/nlu.py, ndr/llm.py)"]
    DB["SQLite<br/>(ndr/db.py)"]

    TMS -->|"GET /v1/ndr?status=open"| Poll
    Poll --> Eng
    Chat --> API
    Ops --> API
    API --> Eng
    Eng --> NLU
    Eng --> DB
    Eng -->|"Idempotent POST + GET verify"| TMS
```

## Core Design Principle

**Rules/LLM only propose intent; the backend decides and verifies.**

Every state-changing customer action goes through:
1. **Collect** required slots (`date` + `slot` for re-attempt; `house` + `street` + `landmark` + `pincode` for address update).
2. **Confirm** explicitly with the customer (`AWAITING_CONFIRMATION`).
3. **Validate** server-side (`Engine.validate`): brand `allowed_actions`, date window (today to +3 days IST, excluding Sundays), valid slot, and live pincode serviceability (`GET /v1/pincodes/{pin}`).
4. **Execute idempotently** (`Engine.do`): computes a deterministic `Idempotency-Key` (`{cid}-{action}-{sha1(payload)[:12]}`), records it in `tms_operations`, and calls `TMS.write(...)`.
5. **Verify by re-reading** (`GET /v1/shipments/{awb}` + `verify_ok`): the agent only tells the customer an action is complete after the TMS state matches the requested write. If a write raises `TMSUncertain` (timeout/lost response), the engine re-reads the shipment first and retries at most once with the **same** `Idempotency-Key`. Unverified outcomes transition to `HUMAN_TAKEOVER` (`needs_human=1`).

## Conversation State Machine

```mermaid
stateDiagram-v2
    [*] --> NEW
    NEW --> WAITING_FOR_CUSTOMER: Opening message sent
    WAITING_FOR_CUSTOMER --> COLLECTING_INFORMATION: Partial info provided
    WAITING_FOR_CUSTOMER --> AWAITING_CONFIRMATION: Complete info / RTO request
    COLLECTING_INFORMATION --> AWAITING_CONFIRMATION: Remaining slots filled
    AWAITING_CONFIRMATION --> COLLECTING_INFORMATION: Customer says no / changes info
    AWAITING_CONFIRMATION --> VALIDATING: Customer confirms yes
    VALIDATING --> EXECUTING_TMS_ACTION: Validation passed
    VALIDATING --> HUMAN_TAKEOVER: Validation failed
    EXECUTING_TMS_ACTION --> RESOLVED: TMS write verified
    EXECUTING_TMS_ACTION --> OPTED_OUT: STOP verified
    EXECUTING_TMS_ACTION --> HUMAN_TAKEOVER: Write failed / unverified
    WAITING_FOR_CUSTOMER --> NO_REPLY: Reminder sent + timeout
    WAITING_FOR_CUSTOMER --> HUMAN_TAKEOVER: Ops takeover
    HUMAN_TAKEOVER --> WAITING_FOR_CUSTOMER: Ops resume
    WAITING_FOR_CUSTOMER --> CLOSED: Abuse / 3 redirects / declined
```

## Components

| Module | Responsibility |
|---|---|
| `ndr/config.py` | Env-based configuration (`TMS_BASE_URL`, `TMS_API_KEY`, `TMS_RATE_PER_MIN`, `OPS_TOKEN`, `DB_PATH`, `EVAL_ENDPOINTS_ENABLED`, `POLL_SECONDS`, `REMINDER_MINUTES`, `GEMINI_API_KEY`). IST clock helper with `FAKE_NOW` override for deterministic tests. |
| `ndr/tms.py` | HTTP client for the Dellivery sandbox (`/v1/*`) with mock fallback (`TMS_STYLE=mock`). Enforces a sliding-window rate limiter (`28 req/min` default), `Retry-After` handling for `429`, exponential backoff on `5xx`/network errors, payload adaptation, response normalization, and `verify_ok()`. |
| `ndr/engine.py` | Ingestion & deduplication (`ndr_id` unique), conversation state machine, per-conversation locking, reminders/no-reply sweep (`tick()`), human takeover/resume, opt-out suppression keyed by hashed phone (`customer_ref`), and ops analytics. |
| `ndr/nlu.py` | Multilingual keyword/regex extraction (`en`, `hi`, `hing`, `ta`) for dates, slots, yes/no, `STOP`, abuse, discount/refund requests, return intent, prepaid intent, and address parsing. |
| `ndr/llm.py` | Optional Gemini intent fallback when `GEMINI_API_KEY` is configured. |
| `ndr/i18n.py` | Localized templates for all 5 NDR reason codes and conversation states in English, Hindi, Hinglish, and Tamil. |
| `ndr/db.py` | SQLite schema (`shipments`, `conversations`, `messages`, `outcomes`, `shipment_events`, `tms_operations`, `opt_outs`, `sync_state`) with thread-safe `RLock`. |
| `ndr/server.py` | `ThreadingHTTPServer` serving `/api/health`, `/api/eval/*`, Bearer-authenticated ops endpoints (`/api/*`), background poll/tick thread, and static UI (`static/index.html`, `static/chat.html`). |

## Security & Reliability

- **Ops auth**: `Authorization: Bearer <OPS_TOKEN>` checked with `hmac.compare_digest`.
- **PII minimization**: Customer phone numbers are SHA-256 hashed into `customer_ref` before storage; raw phone numbers are not stored in SQLite.
- **Opt-out enforcement**: `opt_outs` is keyed by `customer_ref`, suppressing further outbound messages across all AWBs belonging to that customer.
- **Audit trail**: Every shipment records `NDR_RECEIVED`, `CONVERSATION_CREATED`, `CUSTOMER_CONTACTED`, `CUSTOMER_RESPONSE`, `INFO_COLLECTED`, `VALIDATION`, `TMS_ATTEMPT`, `TMS_RESULT`, and terminal state in `shipment_events`.
