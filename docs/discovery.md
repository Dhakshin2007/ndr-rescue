# Discovery Note — Dellivery NDR Rescue

Findings from the client brief, kickoff call, and probing the live Dellivery TMS sandbox at `https://d2fx6o52qv8n2b.cloudfront.net/`.

## Users & Today's Process

- **Primary users:**
  - **D2C shoppers (COD orders):** Receive NDR outreach in English, Hindi, Hinglish, or Tamil to fix a failed first delivery attempt without waiting for a phone call.
  - **Dellivery Ops team:** Currently calls customers manually for ~18% of COD orders that fail on attempt 1 (each RTO costs the brand ₹150–₹200). Uses the Ops Console to monitor metrics, inspect shipment timelines, and take over edge cases.
  - **D2C brand partners (2,000+ brands):** Define allowed actions, tone, and supported languages per brand.
- **Today's workflow (pain points):** Failed delivery → manual spreadsheet/TMS queue → manual phone calls (often unanswered or wrong language) → manual re-entry into TMS (risk of wrong dates, unserviceable pincodes, duplicate reschedules, no audit trail).

## Success Metrics

- **RTO rate:** Reduce failed-COD orders turning into RTO (baseline: ~18% first-attempt failure, ₹150–₹200 cost per RTO).
- **Re-attempt success / rescue rate:** `%` of contacted NDRs with a **verified-in-TMS** rescue action (`reattempt`, `address_update`, or `prepaid`).
- **Resolution time:** Mean and median minutes from NDR creation to verified resolution.
- **Human takeover rate:** `%` of contacted conversations escalated to ops (target: low for routine flows, 100% for unverified TMS writes).
- **Eval accuracy:** Outcome accuracy on the 300-sample multilingual dataset (**300/300 = 100.0%**).
- **Cost per rescued shipment:** `LLM calls × COST_PER_LLM_CALL_INR / rescued` (₹0.00 in pure rules mode; optional Gemini fallback when configured).

## Scope & Non-Scope

- **In scope (v1):**
  - Poll paginated NDR events from the Dellivery TMS sandbox with rate limiting (`28 req/min`), retries/backoff, and `ndr_id` deduplication.
  - Handle all 5 NDR reasons (`CUSTOMER_NOT_REACHABLE`, `ADDRESS_ISSUE`, `FUTURE_DELIVERY_REQUESTED`, `CUSTOMER_REFUSED`, `COD_NOT_READY`) in English, Hindi, Hinglish, and Tamil.
  - Backend-enforced validation (brand allowed actions, IST date window excluding Sundays, live pincode serviceability), explicit confirmation, idempotent TMS write-backs, and re-read verification.
  - Single reminder after inactivity + `NO_REPLY` escalation; `STOP` opt-out suppression; PII hashing (`customer_ref`); no refund/discount promises.
  - Ops Console with filters, timelines, human takeover/resume, and metrics, plus `/api/eval/*` hooks.
- **Out of scope (v1):**
  - Live WhatsApp Business API / Meta template approval (simulated via WhatsApp-style web chat `/chat.html`).
  - Outbound voice calling for non-responders.
  - Issuing refunds, discounts, or payment gateway checkout hosting (only returns TMS-generated `payment_link`).
  - Multi-region HA database (uses SQLite for the single-instance pilot).

## Key Risks & Mitigations

| Risk | Mitigation |
|---|---|
| Duplicate reschedules on flaky network / lost write response | Deterministic `Idempotency-Key` (`{cid}-{action}-{sha1(payload)[:12]}`) + re-read `GET /v1/shipments/{awb}` before retrying once. |
| Hallucinated/wrong actions from LLM or NLU | Rules/LLM only propose intent; backend validates and only confirms to customer after `verify_ok()` passes on TMS re-read. |
| `429` rate limit / `5xx` errors on sandbox | Sliding-window throttle (`28 req/min`), honors `Retry-After`, exponential backoff, escalates unverified writes to `HUMAN_TAKEOVER`. |
| PII leakage or policy violations | Customer phone numbers are SHA-256 hashed before storage; `STOP` enforces cross-AWB opt-out; discount/refund requests never promise payouts. |
| Rollout drift across 2,000 brands | Per-brand config (`BRANDS` in `ndr/config.py`) gates allowed actions and languages server-side. |

## Sandbox API Discovery

Findings from probing `https://d2fx6o52qv8n2b.cloudfront.net/` and adapting [ndr/tms.py](../ndr/tms.py).

## Authentication & Limits

- **Auth header**: `Authorization: Bearer <api_key>` (tenant created via `POST /v1/sandbox/tenants {"name": "..."}`).
- **Rate limit**: `30 requests/min` per API key (`429` with `Retry-After`). The app defaults to `TMS_RATE_PER_MIN=28` with a sliding-window throttle and honors `Retry-After` headers.
- **Reliability**: Sandbox explicitly notes flaky `5xx` behavior; client retries `5xx` and network errors with exponential backoff and raises `TMSUncertain` if retries are exhausted.
- **Test dataset**: A freshly created sandbox tenant starts with `2000` open NDR events (`40` pages at `per_page=50`).

## API Contract vs. Local Mock

| Operation | Local Mock (`mock_tms.py`) | Real Dellivery Sandbox |
|---|---|---|
| List NDRs | `GET /ndr-events?page={page}` (`has_more`) | `GET /v1/ndr?status=open&page={page}&per_page=50` (`next_page: null` at end) |
| Lookup NDR by AWB | (not present) | `GET /v1/ndr?awb={awb}` (returns `ndr_id`, `reason_code`, `customer`, `address`, `attempted_at`) |
| Get shipment | `GET /shipments/{awb}` | `GET /v1/shipments/{awb}` (no top-level `ndr_id`/`reason_code`/`customer`; reason is in `timeline[DELIVERY_FAILED].detail`) |
| Serviceability | `GET /serviceability/{pin}` | `GET /v1/pincodes/{pin}` (`{"pincode", "valid", "serviceable"}`) |
| Re-attempt | `POST /shipments/{awb}/reattempt` | `POST /v1/shipments/{awb}/reattempt` (`date`, `slot`, `note`) → sets `status: "REATTEMPT_SCHEDULED"` and `next_attempt` |
| Address update | `POST /shipments/{awb}/address` (`house`, `street`, `landmark`, `pincode`) | `POST /v1/shipments/{awb}/address` (`line1`, `landmark`, `city`, `pincode`) |
| Switch to prepaid | `POST /shipments/{awb}/prepaid` (`{}`) | `POST /v1/shipments/{awb}/payment-mode` (`{"mode": "prepaid"}`) → sets `payment_mode: "PREPAID_PENDING"` and `payment_link` |
| Confirm RTO | `POST /shipments/{awb}/rto` (`{}`) | `POST /v1/shipments/{awb}/rto` (`{"reason": "..."}`) → sets `status: "RTO_CONFIRMED"` |
| Opt-out | `POST /shipments/{awb}/opt-out` (`{}`) | `POST /v1/shipments/{awb}/opt-out` (`{}`) → sets `opted_out: true` |

## Reason Codes

All five reason codes match between the sandbox and the app:
- `CUSTOMER_NOT_REACHABLE`
- `ADDRESS_ISSUE`
- `FUTURE_DELIVERY_REQUESTED`
- `CUSTOMER_REFUSED`
- `COD_NOT_READY`

## Key Edge Cases Discovered

1. **Missing `ndr_id` and `customer` on `GET /v1/shipments/{awb}`**: `start_for_awb()` now calls `tms.ndr_for_awb(awb)` (`GET /v1/ndr?awb={awb}`) first so `ndr_id`, `reason_code`, `customer.phone`, and `customer.preferred_language` are populated accurately.
2. **Post-write field names**: Re-attempt confirmation appears under `next_attempt` (not `reattempt`), and RTO status is `RTO_CONFIRMED` (not `RTO`/`RTO_INITIATED`). `verify_ok()` accepts both sandbox and mock shapes.
3. **Idempotency & lost-response retry**: Replaying a write with the same `Idempotency-Key` returns `200` and does **not** append a duplicate event to the shipment's `timeline`.
4. **Shared test phone number**: `POST /v1/sandbox/ndr` reuses a default phone number (`9167021521`) across newly created events. Testing `STOP` opt-out therefore suppresses outbound agent messages on subsequent synthetic AWBs created in the same run (expected cross-AWB opt-out behavior).
5. **Initial poll duration**: `Engine.ingest()` collects all 40 pages before inserting into SQLite, so the first poll on a new `sandbox.db` takes ~90 seconds at `28 req/min`. Using `/chat.html` or `/api/eval/conversations` inserts an individual AWB immediately.
6. **Live E2E Verification**: Verified 9 fresh sandbox NDRs across all 5 reason codes (`DLVS29EF0452`, `DLVS49AA9EE0`, `DLVSBE3B2E59`, `DLVSC38CBFED`, `DLVS5DE02CE3`, `DLVS2C2D129F`, `DLVS3E7147D7`, `DLVS48116B6D`, `DLVS43F1025B`), including simulated lost-response retry with `Idempotency-Key: 9-reattempt-f917acec784b` (single `REATTEMPT_SCHEDULED` event confirmed in TMS timeline).
