import json, re, threading, time, os, mimetypes, hmac
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from . import config
from .db import DB
from .engine import Engine
STATIC = os.path.join(os.path.dirname(__file__), "..", "static")
def make_app(db_path=None, tms_factory=None):
    db = DB(db_path or config.cfg()["DB_PATH"]); return Engine(db, tms_factory)
def make_handler(eng):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def out(self, code, obj, ctype="application/json"):
            b = obj if isinstance(obj, bytes) else json.dumps(obj, default=str).encode()
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
            self.send_header("Access-Control-Allow-Origin", "*"); self.send_header("Access-Control-Allow-Headers", "*"); self.send_header("Access-Control-Allow-Methods", "*")
            self.end_headers(); self.wfile.write(b)
        def body(self):
            n = int(self.headers.get("Content-Length") or 0)
            try: return json.loads(self.rfile.read(n) or b"{}")
            except Exception: return {}
        def authed(self):
            tok = (self.headers.get("Authorization") or "").replace("Bearer ", "")
            return hmac.compare_digest(tok, config.cfg()["OPS_TOKEN"])
        def do_OPTIONS(self): self.out(204, b"")
        def do_HEAD(self):
            self.send_response(200 if urlparse(self.path).path in ("/", "/api/health", "/chat.html") else 404)
            self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", "0"); self.end_headers()
        def do_GET(self): self.route("GET")
        def do_POST(self): self.route("POST")
        def route(self, m):
            u = urlparse(self.path); p = u.path; qs = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if m == "GET" and p == "/api/health": return self.out(200, {"ok": True})
                if p.startswith("/api/eval/"):
                    if not config.cfg()["EVAL_ENDPOINTS_ENABLED"]: return self.out(404, {"error": "disabled"})
                    if m == "POST" and p == "/api/eval/conversations":
                        b = self.body()
                        if not b.get("awb") or not b.get("tms_api_key"): return self.out(400, {"error": "awb and tms_api_key required"})
                        cid, msgs = eng.start_for_awb(b["awb"], b["tms_api_key"])
                        if not cid: return self.out(422, {"error": "no supported NDR for this AWB"})
                        return self.out(200, {"conversation_id": cid, "messages": [{"text": x} for x in msgs]})
                    mm = re.fullmatch(r"/api/eval/conversations/(\d+)/messages", p)
                    if m == "POST" and mm:
                        cid = int(mm.group(1))
                        if not eng.conv(cid): return self.out(404, {"error": "not found"})
                        txt = self.body().get("text")
                        if not isinstance(txt, str) or not txt.strip(): return self.out(400, {"error": "text required"})
                        return self.out(200, {"messages": [{"text": x} for x in eng.handle(cid, txt)]})
                if p.startswith("/api/"):
                    if not self.authed(): return self.out(401, {"error": "unauthorized"})
                    return self.ops(m, p, qs)
                f = "index.html" if p == "/" else p.lstrip("/")
                fp = os.path.normpath(os.path.join(STATIC, f))
                if fp.startswith(os.path.normpath(STATIC)) and os.path.isfile(fp):
                    return self.out(200, open(fp, "rb").read(), mimetypes.guess_type(fp)[0] or "text/html")
                self.out(404, {"error": "not found"})
            except Exception as e:
                self.out(500, {"error": "internal", "type": type(e).__name__})
        def ops(self, m, p, qs):
            db = eng.db
            if p == "/api/analytics/overview": return self.out(200, eng.analytics())
            if p == "/api/shipments":
                w_, a = [], []
                for k, col in (("reason", "s.reason_code"), ("brand", "s.brand"), ("language", "c.language"), ("state", "c.state"), ("outcome", "c.outcome")):
                    if qs.get(k): w_.append(f"{col}=?"); a.append(qs[k])
                if qs.get("awb"): w_.append("s.awb LIKE ?"); a.append("%" + qs["awb"] + "%")
                lim = min(int(qs.get("limit", 100)), 500); off = int(qs.get("offset", 0))
                rows = db.q("SELECT s.awb,s.brand,s.reason_code,s.ndr_at,s.status,c.id conversation_id,c.state,c.language,c.outcome,c.needs_human FROM shipments s JOIN conversations c ON c.shipment_id=s.id"
                            + (" WHERE " + " AND ".join(w_) if w_ else "") + " ORDER BY s.ndr_at DESC LIMIT ? OFFSET ?", (*a, lim, off))
                return self.out(200, {"items": rows})
            mm = re.fullmatch(r"/api/shipments/([^/]+)(/timeline)?", p)
            if mm:
                s = db.one("SELECT * FROM shipments WHERE awb=?", (mm.group(1),))
                if not s: return self.out(404, {"error": "not found"})
                if mm.group(2): return self.out(200, {"items": db.q("SELECT event_type,event_description,safe_metadata,created_at FROM shipment_events WHERE shipment_id=? ORDER BY id", (s["id"],))})
                s.pop("customer_ref", None); return self.out(200, s)
            if p == "/api/conversations":
                return self.out(200, {"items": db.q("SELECT id,awb,language,state,outcome,assigned_agent,needs_human FROM conversations ORDER BY updated_at DESC LIMIT 200")})
            mm = re.fullmatch(r"/api/conversations/(\d+)(?:/(takeover|messages|resume))?", p)
            if mm:
                cid = int(mm.group(1)); c = eng.conv(cid)
                if not c: return self.out(404, {"error": "not found"})
                act = mm.group(2)
                if m == "GET" and not act:
                    s = db.one("SELECT awb,brand,reason_code,payment_mode,status,ndr_at,id FROM shipments WHERE id=?", (c["shipment_id"],))
                    return self.out(200, {"conversation": {k: c[k] for k in ("id", "awb", "language", "state", "mode", "outcome", "assigned_agent", "needs_human")},
                                          "proposed_outcome": json.loads(c["slots"]).get("action"), "shipment": s, "messages": eng.messages(cid),
                                          "outcomes": db.q("SELECT action,validation_status,execution_status,created_at FROM outcomes WHERE conversation_id=?", (cid,)),
                                          "timeline": db.q("SELECT event_type,event_description,created_at FROM shipment_events WHERE shipment_id=? ORDER BY id", (s["id"],))})
                b = self.body(); agent = b.get("agent", "ops")
                if m == "POST" and act == "takeover": return self.out(200 if eng.takeover(cid, agent) else 409, {"ok": eng.conv(cid)["state"] == "HUMAN_TAKEOVER"})
                if m == "POST" and act == "messages": ok = eng.human_send(cid, agent, b.get("text", "")); return self.out(200 if ok else 409, {"ok": ok})
                if m == "POST" and act == "resume": ok = eng.resume(cid); return self.out(200 if ok else 409, {"ok": ok})
            if m == "POST" and p == "/api/admin/poll": return self.out(200, {"new": eng.ingest()})
            if m == "POST" and p == "/api/admin/tick": return self.out(200, {"reminders": eng.tick()})
            self.out(404, {"error": "not found"})
    return H
def serve(eng, port, background=True):
    srv = ThreadingHTTPServer(("0.0.0.0", port), make_handler(eng)); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
def main():
    c = config.cfg(); eng = make_app()
    def loop():
        while True:
            try: eng.ingest(); eng.tick()
            except Exception as e: print("poll error", type(e).__name__)
            time.sleep(c["POLL_SECONDS"])
    threading.Thread(target=loop, daemon=True).start()
    print("listening on", c["PORT"]); ThreadingHTTPServer(("0.0.0.0", c["PORT"]), make_handler(eng)).serve_forever()
if __name__ == "__main__": main()
