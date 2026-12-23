import json, re, os, threading, datetime as dt
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
KEY = os.environ.get("MOCK_KEY", "test-key"); REASONS = ["CUSTOMER_NOT_REACHABLE", "ADDRESS_ISSUE", "FUTURE_DELIVERY_REQUESTED", "CUSTOMER_REFUSED", "COD_NOT_READY"]
class State:
    def __init__(s, n=120):
        s.l = threading.Lock(); s.idem = {}; s.writes = []; s.drop_next = 0; s.fail_next = 0
        s.ships = {}
        for i in range(n):
            awb = f"DLV{i:06d}"
            s.ships[awb] = dict(awb=awb, ndr_id=f"NDR{i:06d}", brand=["Acme", "Zest", "Kiko"][i % 3], reason=REASONS[i % 5], payment_mode="COD", status="NDR",
                                phone=f"98{i:08d}", pincode="500081", language=["english", "hinglish", "hindi", "tamil"][i % 4],
                                created_at=(dt.datetime(2026, 12, 23, 8) + dt.timedelta(minutes=i)).isoformat())
S = State()
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def out(self, c, o):
        b = json.dumps(o).encode(); self.send_response(c); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def go(self, m):
        p = self.path.split("?")[0]; q = self.path.split("?")[1] if "?" in self.path else ""
        n = int(self.headers.get("Content-Length") or 0); body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        if p.startswith("/_admin"):
            S.drop_next = body.get("drop_next", 0); S.fail_next = body.get("fail_next", 0); return self.out(200, {"writes": len(S.writes)})
        if self.headers.get("X-API-Key") != KEY: return self.out(401, {"error": "bad key"})
        with S.l:
            if m == "GET" and p == "/ndr-events":
                pg = int(re.search(r"page=(\d+)", q).group(1)) if "page=" in q else 1; rows = list(S.ships.values())
                return self.out(200, {"data": rows[(pg - 1) * 50: pg * 50], "page": pg, "has_more": pg * 50 < len(rows)})
            mm = re.fullmatch(r"/shipments/([^/]+)", p)
            if m == "GET" and mm: s = S.ships.get(mm.group(1)); return self.out(200, s) if s else self.out(404, {})
            mm = re.fullmatch(r"/serviceability/(\d+)", p)
            if m == "GET" and mm: return self.out(200, {"serviceable": not mm.group(1).startswith("9")})
            mm = re.fullmatch(r"/shipments/([^/]+)/(reattempt|address|prepaid|rto|opt-out)", p)
            if m == "POST" and mm:
                if S.fail_next > 0: S.fail_next -= 1; return self.out(500, {"error": "boom"})
                k = self.headers.get("Idempotency-Key")
                if k in S.idem: return self.out(200, S.idem[k])
                s = S.ships.get(mm.group(1)); a = mm.group(2)
                if not s: return self.out(404, {})
                if a == "reattempt":
                    d = dt.date.fromisoformat(body["date"]); t0 = dt.date(2026, 12, 24)
                    if d < t0 or d > t0 + dt.timedelta(3) or d.weekday() == 6 or body["slot"] not in ("morning", "afternoon", "evening"): return self.out(400, {"error": "invalid"})
                    s["reattempt"] = body
                elif a == "address": s["address"] = body
                elif a == "prepaid": s["payment_link"] = f"https://pay.example/{s['awb']}"
                elif a == "rto": s["status"] = "RTO"
                else: s["opted_out"] = True
                S.writes.append((a, s["awb"], k)); S.idem[k] = {"ok": True}
                if S.drop_next > 0: S.drop_next -= 1; return self.out(500, {"error": "response lost"})
                return self.out(200, {"ok": True})
        self.out(404, {})
    def do_GET(self): self.go("GET")
    def do_POST(self): self.go("POST")
def serve(port=9100): srv = ThreadingHTTPServer(("0.0.0.0", port), H); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
if __name__ == "__main__": serve(int(os.environ.get("MOCK_PORT", 9100))); threading.Event().wait()
