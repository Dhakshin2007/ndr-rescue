import json, os, time, threading, urllib.request, urllib.error, collections
class TMSUncertain(Exception): pass
class TMSRejected(Exception):
    def __init__(s, code, body): super().__init__(f"{code}"); s.code, s.body = code, body
_win = collections.defaultdict(collections.deque); _wl = threading.Lock()
# ---- Dellivery sandbox routes (default) & mock routes (TMS_STYLE=mock) ----
ROUTES = {
    "events": "/v1/ndr?status=open&page={page}&per_page=50",
    "ndr_by_awb": "/v1/ndr?awb={awb}",
    "shipment": "/v1/shipments/{awb}",
    "serviceable": "/v1/pincodes/{pin}",
    "reattempt": "/v1/shipments/{awb}/reattempt",
    "address_update": "/v1/shipments/{awb}/address",
    "prepaid": "/v1/shipments/{awb}/payment-mode",
    "rto": "/v1/shipments/{awb}/rto",
    "opt_out": "/v1/shipments/{awb}/opt-out",
}
MOCK_ROUTES = {
    "events": "/ndr-events?page={page}",
    "shipment": "/shipments/{awb}",
    "serviceable": "/serviceability/{pin}",
    "reattempt": "/shipments/{awb}/reattempt",
    "address_update": "/shipments/{awb}/address",
    "prepaid": "/shipments/{awb}/prepaid",
    "rto": "/shipments/{awb}/rto",
    "opt_out": "/shipments/{awb}/opt-out",
}
def _active_routes(routes=None):
    if routes is not None: return routes
    return MOCK_ROUTES if os.environ.get("TMS_STYLE", "").lower() == "mock" else ROUTES
def normalize(r):
    g = lambda *k: next((r[x] for x in k if x in r and r[x] is not None), None)
    cust = r.get("customer") if isinstance(r.get("customer"), dict) else {}
    addr = r.get("address") if isinstance(r.get("address"), dict) else {}
    tl = r.get("timeline") if isinstance(r.get("timeline"), list) else []
    reason = g("reason", "reason_code", "ndr_reason")
    if not reason:
        for ev in tl:
            if ev.get("event") == "DELIVERY_FAILED" and ev.get("detail"):
                reason = ev["detail"]; break
    return dict(awb=g("awb", "awb_number"), ndr_id=str(g("ndr_id", "event_id", "id") or f"NDR-{g('awb', 'awb_number')}"), brand=g("brand", "brand_name") or "Brand",
                reason=reason, payment_mode=g("payment_mode"), status=g("status", "shipment_status"),
                phone=g("phone", "customer_phone") or cust.get("phone"),
                pincode=g("pincode") or addr.get("pincode"),
                language=g("language") or cust.get("preferred_language"),
                created_at=g("created_at", "ndr_at", "attempted_at"),
                payment_link=g("payment_link"), raw=r)
def verify_ok(action, payload, ship):
    r = ship.get("raw", {})
    if action == "reattempt":
        na = r.get("next_attempt") or r.get("reattempt") or {}
        return na.get("date") == payload["date"] and na.get("slot") == payload["slot"]
    if action == "address_update": return (r.get("address") or {}).get("pincode") == payload["pincode"]
    if action == "prepaid": return bool(r.get("payment_link"))
    if action == "rto": return str(r.get("status", "")).upper() in ("RTO", "RTO_INITIATED", "RTO_CONFIRMED")
    if action == "opt_out": return bool(r.get("opted_out"))
    return False
class TMS:
    def __init__(self, base, key, rate=28, timeout=10, retries=4, backoff=0.4, routes=None):
        self.base, self.key, self.rate, self.timeout, self.retries, self.backoff = base.rstrip("/"), key, rate, timeout, retries, backoff
        self.routes = _active_routes(routes)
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
                    last = e.code
                    ra = e.headers.get("Retry-After") if e.headers else None
                    delay = float(ra) if ra and ra.replace(".", "", 1).isdigit() else self.backoff * 2 ** i
                    time.sleep(delay); continue
                raise TMSRejected(e.code, txt)
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
                last = str(e); time.sleep(self.backoff * 2 ** i)
        raise TMSUncertain(str(last))
    def events(self):
        page = 1
        while True:
            d = self._req("GET", self.routes["events"].format(page=page))
            rows = d.get("data", d.get("events", d.get("items", []))) if isinstance(d, dict) else d
            for r in rows: yield normalize(r)
            if len(rows) < 50 or (isinstance(d, dict) and (d.get("has_more") is False or ("next_page" in d and d.get("next_page") is None))): return
            page += 1
    def ndr_for_awb(self, awb):
        if "ndr_by_awb" in self.routes:
            d = self._req("GET", self.routes["ndr_by_awb"].format(awb=awb))
            rows = d.get("data", d.get("events", d.get("items", []))) if isinstance(d, dict) else d
            if rows: return normalize(rows[0])
        return self.shipment(awb)
    def shipment(self, awb): return normalize(self._req("GET", self.routes["shipment"].format(awb=awb)))
    def serviceable(self, pin):
        d = self._req("GET", self.routes["serviceable"].format(pin=pin)); return bool(d.get("serviceable", d.get("is_serviceable")))
    def write(self, action, awb, payload, idem):
        path = self.routes[action].format(awb=awb)
        body = dict(payload or {})
        if action == "address_update" and "line1" not in body and path.startswith("/v1/"):
            body = {"line1": ", ".join(x for x in (body.get("house"), body.get("street")) if x),
                    "landmark": body.get("landmark", ""), "city": body.get("city", ""), "pincode": body.get("pincode", "")}
        elif action == "prepaid" and path.endswith("/payment-mode"):
            body = {"mode": "prepaid"}
        elif action == "rto" and "reason" not in body and path.startswith("/v1/"):
            body = {"reason": "customer_refused"}
        elif action == "reattempt" and "note" not in body and path.startswith("/v1/"):
            body["note"] = "scheduled via NDR rescue"
        return self._req("POST", path, body, idem)
