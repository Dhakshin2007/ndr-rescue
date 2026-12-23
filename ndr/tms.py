import json, time, threading, urllib.request, urllib.error, collections
class TMSUncertain(Exception): pass
class TMSRejected(Exception):
    def __init__(s, code, body): super().__init__(f"{code}"); s.code, s.body = code, body
_win = collections.defaultdict(collections.deque); _wl = threading.Lock()
# ---- ADAPT THESE to the real Dellivery sandbox docs ----
ROUTES = {
    "events": "/ndr-events?page={page}",
    "shipment": "/shipments/{awb}",
    "serviceable": "/serviceability/{pin}",
    "reattempt": "/shipments/{awb}/reattempt",
    "address_update": "/shipments/{awb}/address",
    "prepaid": "/shipments/{awb}/prepaid",
    "rto": "/shipments/{awb}/rto",
    "opt_out": "/shipments/{awb}/opt-out",
}
def normalize(r):
    g = lambda *k: next((r[x] for x in k if x in r and r[x] is not None), None)
    return dict(awb=g("awb", "awb_number"), ndr_id=str(g("ndr_id", "event_id", "id")), brand=g("brand", "brand_name") or "Brand",
                reason=g("reason", "reason_code", "ndr_reason"), payment_mode=g("payment_mode"), status=g("status", "shipment_status"),
                phone=g("phone", "customer_phone"), pincode=g("pincode"), language=g("language"), created_at=g("created_at", "ndr_at"),
                payment_link=g("payment_link"), raw=r)
def verify_ok(action, payload, ship):
    r = ship.get("raw", {})
    if action == "reattempt": return (r.get("reattempt") or {}).get("date") == payload["date"] and (r.get("reattempt") or {}).get("slot") == payload["slot"]
    if action == "address_update": return (r.get("address") or {}).get("pincode") == payload["pincode"]
    if action == "prepaid": return bool(r.get("payment_link"))
    if action == "rto": return str(r.get("status", "")).upper() in ("RTO", "RTO_INITIATED")
    if action == "opt_out": return bool(r.get("opted_out"))
    return False
class TMS:
    def __init__(self, base, key, rate=28, timeout=10, retries=4, backoff=0.4):
        self.base, self.key, self.rate, self.timeout, self.retries, self.backoff = base.rstrip("/"), key, rate, timeout, retries, backoff
    def _throttle(self):
        while True:
            with _wl:
                d = _win[self.key]; t = time.time()
                while d and t - d[0] > 60: d.popleft()
                if len(d) < self.rate: d.append(t); return
                wait = 60 - (t - d[0]) + 0.05
            time.sleep(wait)
    def _req(self, method, path, body=None, idem=None):
        last = None
        for i in range(self.retries + 1):
            self._throttle()
            h = {"X-API-Key": self.key, "Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
            if idem: h["Idempotency-Key"] = idem
            req = urllib.request.Request(self.base + path, data=json.dumps(body).encode() if body is not None else None, headers=h, method=method)
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as r: return json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e:
                txt = e.read().decode(errors="ignore")
                if e.code == 429 or e.code >= 500:
                    last = e.code; time.sleep(self.backoff * 2 ** i); continue
                raise TMSRejected(e.code, txt)
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                last = str(e); time.sleep(self.backoff * 2 ** i)
        raise TMSUncertain(str(last))
    def events(self):
        page = 1
        while True:
            d = self._req("GET", ROUTES["events"].format(page=page))
            rows = d.get("data", d.get("events", d.get("items", []))) if isinstance(d, dict) else d
            for r in rows: yield normalize(r)
            if len(rows) < 50 or (isinstance(d, dict) and d.get("has_more") is False): return
            page += 1
    def shipment(self, awb): return normalize(self._req("GET", ROUTES["shipment"].format(awb=awb)))
    def serviceable(self, pin):
        d = self._req("GET", ROUTES["serviceable"].format(pin=pin)); return bool(d.get("serviceable", d.get("is_serviceable")))
    def write(self, action, awb, payload, idem): return self._req("POST", ROUTES[action].format(awb=awb), payload, idem)
