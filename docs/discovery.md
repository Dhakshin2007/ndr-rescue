# Sandbox Discovery Notes

Findings from probing the live Dellivery TMS sandbox at `https://d2fx6o52qv8n2b.cloudfront.net/` and adapting [ndr/tms.py](../ndr/tms.py).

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
