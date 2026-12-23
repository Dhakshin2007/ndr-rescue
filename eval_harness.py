"""Evaluation harness for the 300-sample Dellivery NDR conversation dataset.

Usage:
    python eval_harness.py path/to/sample_conversations.jsonl [--limit 300] [--show-failures 20]
"""
import argparse
import collections
import datetime as dt
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))

# Deterministic weekday anchor (Wed 2026-12-23 IST -> offsets +1/+2 are Thu/Fri, not Sunday)
os.environ.setdefault("FAKE_NOW", "2026-12-23T10:00:00")
os.environ.setdefault("REMINDER_MINUTES", "60")
os.environ.setdefault("TMS_RATE_PER_MIN", "100000")
os.environ.setdefault("TMS_STYLE", "mock")

from ndr import config, server  # noqa: E402
from ndr.tms import normalize  # noqa: E402


class InMemoryTMS:
    """Fast deterministic mock TMS for running all 300 eval conversations offline."""

    def __init__(self):
        self.ships = {}

    def seed(self, awb, ndr_id, brand, reason, language, phone):
        self.ships[awb] = {
            "awb": awb,
            "ndr_id": ndr_id,
            "brand": brand,
            "reason": reason,
            "payment_mode": "COD",
            "status": "NDR",
            "phone": phone,
            "pincode": "500081",
            "language": language,
            "created_at": config.now().isoformat(),
        }

    def events(self):
        return [normalize(s) for s in self.ships.values()]

    def ndr_for_awb(self, awb):
        return normalize(self.ships[awb])

    def shipment(self, awb):
        return normalize(self.ships[awb])

    def serviceable(self, pin):
        return len(str(pin)) == 6 and str(pin).isdigit() and not str(pin).startswith("9")

    def write(self, action, awb, payload, idem):
        s = self.ships[awb]
        if action == "reattempt":
            s["next_attempt"] = {"date": payload["date"], "slot": payload["slot"]}
            s["status"] = "REATTEMPT_SCHEDULED"
        elif action == "address_update":
            s["address"] = {
                "line1": ", ".join(x for x in (payload.get("house"), payload.get("street")) if x),
                "landmark": payload.get("landmark", ""),
                "pincode": payload.get("pincode", ""),
            }
        elif action == "prepaid":
            s["payment_link"] = f"https://pay.dellivery.example/{awb}"
            s["payment_mode"] = "PREPAID_PENDING"
        elif action == "rto":
            s["status"] = "RTO_CONFIRMED"
        elif action == "opt_out":
            s["opted_out"] = True
        return {"ok": True}


def run_eval(dataset_path, limit=None, show_failures=20):
    with open(dataset_path, encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    if limit:
        rows = rows[:limit]

    tms = InMemoryTMS()
    db_file = tempfile.mktemp(suffix=".db")
    eng = server.make_app(db_file, lambda key=None: tms)

    passed = 0
    by_gold = collections.defaultdict(lambda: [0, 0])
    by_lang = collections.defaultdict(lambda: [0, 0])
    failures = []

    for i, row in enumerate(rows):
        conv_ref = row["conversation_id"]
        awb = f"EVAL{i:06d}"
        ndr_id = f"NDR_{conv_ref}"
        lang = row.get("language", "en")
        gold = row["gold"]
        expected = gold["action"]

        # Unique synthetic phone per sample so opt_out doesn't bleed across conversations
        tms.seed(awb, ndr_id, row.get("brand", "Brand"), row["reason_code"], lang, f"90000{i:05d}")
        cid = eng.start(tms.ndr_for_awb(awb))

        turns = row.get("customer_turns") or []
        if not turns:
            t0 = config.now()
            eng.tick(t0 + dt.timedelta(minutes=61))
            eng.tick(t0 + dt.timedelta(minutes=125))
        else:
            for turn in turns:
                eng.handle(cid, turn)

        actual = eng.conv(cid)["outcome"]
        state = eng.conv(cid)["state"]
        ok = actual == expected

        by_gold[expected][1] += 1
        by_lang[lang][1] += 1
        if ok:
            passed += 1
            by_gold[expected][0] += 1
            by_lang[lang][0] += 1
        else:
            failures.append((conv_ref, lang, row["reason_code"], expected, actual, state, turns))

    total = len(rows)
    print(f"OVERALL: {passed}/{total} ({100.0 * passed / total:.1f}%)")
    print("\nBY GOLD ACTION:")
    for k, (ok_n, tot_n) in sorted(by_gold.items()):
        print(f"  {k:16s} {ok_n:3d}/{tot_n:3d} ({100.0 * ok_n / tot_n:5.1f}%)")
    print("\nBY LANGUAGE:")
    for k, (ok_n, tot_n) in sorted(by_lang.items()):
        print(f"  {k:10s} {ok_n:3d}/{tot_n:3d} ({100.0 * ok_n / tot_n:5.1f}%)")
    if failures and show_failures:
        print(f"\nSAMPLE FAILURES (showing {min(show_failures, len(failures))} of {len(failures)}):")
        for conv_ref, lang, reason, expected, actual, state, turns in failures[:show_failures]:
            print(f"  {conv_ref} [{lang}/{reason}] expected={expected} actual={actual} state={state} turns={turns}")

    try:
        os.remove(db_file)
    except OSError:
        pass
    return passed, total


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dataset", help="Path to sample_conversations.jsonl")
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--show-failures", type=int, default=20)
    args = p.parse_args()
    run_eval(args.dataset, args.limit, args.show_failures)
