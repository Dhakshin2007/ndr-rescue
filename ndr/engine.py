import json, hashlib, threading, datetime as dt, statistics
from . import nlu, config
from .i18n import t
from .tms import TMS, TMSUncertain, TMSRejected, verify_ok
from . import llm
TERMINAL = {"RESOLVED", "NO_REPLY", "OPTED_OUT", "CLOSED"}
OUTCOME_FOR = {"reattempt": "reattempt", "address_update": "address_update", "prepaid": "prepaid", "rto": "rto", "opt_out": "opt_out"}
RESCUE_ACTIONS = ("reattempt", "address_update", "prepaid")
_locks = {}; _lg = threading.Lock()
def lock(cid):
    with _lg: return _locks.setdefault(cid, threading.RLock())
def iso(): return config.now().isoformat(timespec="seconds")
def ref(phone, awb): return hashlib.sha256(f"{phone or awb}".encode()).hexdigest()[:24]
class Engine:
    def __init__(self, db, tms_factory=None):
        self.db = db; self.tms_for = tms_factory or (lambda key=None: TMS(config.cfg()["TMS_BASE_URL"], key or config.cfg()["TMS_API_KEY"], config.cfg()["TMS_RATE_PER_MIN"]))
    # ---------- timeline / messages ----------
    def ev(self, sid, typ, desc, meta=None):
        self.db.x("INSERT INTO shipment_events(shipment_id,event_type,event_description,safe_metadata,created_at) VALUES(?,?,?,?,?)", (sid, typ, desc, json.dumps(meta or {}), iso()))
    def conv(self, cid): return self.db.one("SELECT * FROM conversations WHERE id=?", (cid,))
    def setc(self, cid, **kw):
        kw["updated_at"] = iso(); cols = ",".join(f"{k}=?" for k in kw)
        self.db.x(f"UPDATE conversations SET {cols} WHERE id=?", (*kw.values(), cid))
    def opted_out(self, ref_): return bool(self.db.one("SELECT 1 x FROM opt_outs WHERE customer_reference=?", (ref_,)))
    def send(self, cid, text, sender="agent"):
        c = self.conv(cid); s = self.db.one("SELECT customer_ref FROM shipments WHERE id=?", (c["shipment_id"],))
        if self.opted_out(s["customer_ref"]) and sender != "system_optout_ack": return False
        if sender == "agent" and c["state"] == "HUMAN_TAKEOVER": return False
        self.db.x("INSERT INTO messages(conversation_id,sender,content,created_at) VALUES(?,?,?,?)", (cid, sender, text, iso()))
        self.setc(cid, last_out_at=iso()); return True
    def messages(self, cid): return self.db.q("SELECT sender,content,created_at FROM messages WHERE conversation_id=? ORDER BY id", (cid,))
    # ---------- ingestion ----------
    def ingest(self, tms=None):
        tms = tms or self.tms_for(); new = 0
        events = sorted(tms.events(), key=lambda e: e.get("created_at") or "", reverse=True)
        for e in events:
            if self.start(e): new += 1
        self.db.x("INSERT OR REPLACE INTO sync_state VALUES('last_poll',?)", (iso(),))
        return new
    def start(self, e):
        if self.db.one("SELECT 1 x FROM shipments WHERE ndr_id=?", (e["ndr_id"],)): return None
        r = e["reason"]
        if r not in [k[5:] for k in __import__("ndr.i18n", fromlist=["T"]).T if k.startswith("open_")]: return None
        ts = iso()
        try:
            sid = self.db.x("INSERT INTO shipments(awb,ndr_id,brand,reason_code,payment_mode,status,customer_ref,pincode,ndr_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                            (e["awb"], e["ndr_id"], e["brand"], r, e["payment_mode"], e["status"], ref(e["phone"], e["awb"]), e["pincode"], e["created_at"] or ts, ts, ts))
        except Exception: return None
        lang = {"english": "en", "hindi": "hi", "hinglish": "hing", "tamil": "ta"}.get(str(e.get("language") or "").lower(), e.get("language") if e.get("language") in ("en", "hi", "hing", "ta") else "en")
        mode = {"CUSTOMER_NOT_REACHABLE": "avail", "ADDRESS_ISSUE": "address", "FUTURE_DELIVERY_REQUESTED": "reattempt", "CUSTOMER_REFUSED": "refused", "COD_NOT_READY": "cod"}[r]
        cid = self.db.x("INSERT INTO conversations(shipment_id,awb,language,state,mode,created_at,updated_at) VALUES(?,?,?,?,?,?,?)", (sid, e["awb"], lang, "NEW", mode, ts, ts))
        self.ev(sid, "NDR_RECEIVED", "NDR received", {"reason": r}); self.ev(sid, "CONVERSATION_CREATED", "Conversation created", {"conversation_id": cid})
        sh = self.db.one("SELECT * FROM shipments WHERE id=?", (sid,))
        if self.send(cid, t(lang, "open_" + r, brand=e["brand"], awb=e["awb"])):
            self.setc(cid, state="WAITING_FOR_CUSTOMER"); self.ev(sid, "CUSTOMER_CONTACTED", "Customer contacted")
        return cid
    def start_for_awb(self, awb, key):
        tms = self.tms_for(key); e = tms.ndr_for_awb(awb) if hasattr(tms, "ndr_for_awb") else tms.shipment(awb)
        s = self.db.one("SELECT id FROM shipments WHERE ndr_id=?", (e["ndr_id"],))
        if not s: self.start(e); s = self.db.one("SELECT id FROM shipments WHERE ndr_id=?", (e["ndr_id"],))
        if not s: return None, []
        c = self.db.one("SELECT id FROM conversations WHERE shipment_id=?", (s["id"],))
        self.db.x("INSERT OR REPLACE INTO sync_state VALUES(?,?)", (f"key:{c['id']}", key))
        return c["id"], [m["content"] for m in self.messages(c["id"]) if m["sender"] == "agent"][:1]
    # ---------- prompts ----------
    def missing(self, sl):
        for k in ("house", "street", "landmark", "pincode"):
            if not sl.get(k): return k
    def prompt(self, c, sl):
        L, m = c["language"], c["mode"]
        if m in ("avail", "reattempt"):
            if not sl.get("date") and not sl.get("slot"): return t(L, "ask_when")
            return t(L, "ask_date" if not sl.get("date") else "ask_slot")
        if m == "address": return t(L, "ask_" + self.missing(sl))
        r = self.db.one("SELECT brand,awb,reason_code FROM shipments WHERE id=?", (c["shipment_id"],))
        return t(L, "open_" + r["reason_code"], brand=r["brand"], awb=r["awb"])
    # ---------- main turn ----------
    def handle(self, cid, text):
        with lock(cid):
            c = self.conv(cid); sid = c["shipment_id"]
            self.db.x("INSERT INTO messages(conversation_id,sender,content,created_at) VALUES(?,?,?,?)", (cid, "customer", text, iso()))
            self.setc(cid, last_in_at=iso()); self.ev(sid, "CUSTOMER_RESPONSE", "Customer response received")
            if c["state"] in ("OPTED_OUT", "HUMAN_TAKEOVER"): return []
            if c["state"] == "NO_REPLY": self.setc(cid, state="WAITING_FOR_CUSTOMER"); c = self.conv(cid)
            L = nlu.detect_lang(text, c["language"])
            if L != c["language"]: self.setc(cid, language=L); c = self.conv(cid)
            today = config.now().date(); n = nlu.analyze(text, today); sl = json.loads(c["slots"] or "{}"); out = []
            def say(key, **kw): out.append(t(c["language"], key, **kw))
            if n["abuse"]:
                say("abuse"); self.setc(cid, state="CLOSED", outcome="close_politely"); self.ev(sid, "CONVERSATION_CLOSED", "Closed after abusive message"); return self.flush(cid, out)
            if n["stop"]:
                self.do(c, "opt_out", {}, out); return self.flush(cid, out)
            if c["state"] in ("RESOLVED", "CLOSED"):
                say("already"); return self.flush(cid, out)
            if n["discount"]:
                say("discount"); self.setc(cid, outcome="no_promise"); out.append(self.prompt(c, sl)); return self.flush(cid, out)
            if sl.get("menu_open") and text.strip().rstrip(".") in ("1", "2", "3", "4"):
                choice = text.strip().rstrip(".")
                sl.pop("menu_open", None)
                if choice == "1":
                    self.setc(cid, mode="reattempt", state="COLLECTING_INFORMATION", slots=json.dumps({k: v for k, v in sl.items() if k not in ("action", "payload", "asking")}))
                    say("ask_when"); return self.flush(cid, out)
                if choice == "2":
                    self.setc(cid, mode="address", state="COLLECTING_INFORMATION", slots=json.dumps({"asking": "house"}))
                    say("ask_house"); return self.flush(cid, out)
                if choice == "3":
                    self.setc(cid, state="HUMAN_TAKEOVER", needs_human=1, slots=json.dumps(sl))
                    self.ev(sid, "HUMAN_TAKEOVER", "Customer requested executive")
                    out.append(("ACK", t(c["language"], "handoff"))); return self.flush(cid, out)
                self.setc(cid, slots=json.dumps(sl))
                say("ask_other"); return self.flush(cid, out)
            if n["greet"] and c["state"] != "AWAITING_CONFIRMATION" and not (n["date"] or n["slot"] or n["yes"] or n["no"] or n["prepaid"] or n["ret"]):
                sl["menu_open"] = True
                self.setc(cid, slots=json.dumps(sl))
                say("menu"); return self.flush(cid, out)
            mode = c["mode"]; switched = False
            if c["state"] == "AWAITING_CONFIRMATION":
                short = len(text.split()) <= 3
                new_info = n["date"] or n["slot"] or n["date_err"] or (mode == "address" and not (short and (n["yes"] or n["no"])) and nlu.parse_address(text))
                if n["yes"] and not new_info:
                    a = sl["action"]; self.do(c, a, sl["payload"], out); return self.flush(cid, out)
                if n["no"] and not new_info:
                    if mode == "rto": mode = "reattempt"
                    sl = {}
                    self.setc(cid, mode=mode, state="COLLECTING_INFORMATION", slots=json.dumps(sl)); c = self.conv(cid)
                    out.append(self.prompt(c, sl)); return self.flush(cid, out)
                if mode == "rto": mode = "reattempt"; switched = True
                sl = {k: v for k, v in sl.items() if k not in ("action", "payload")}
            if mode == "avail":
                if n["date"] or n["slot"] or n["yes"]: mode = "reattempt"; switched = True
                elif n["no"]:
                    say("close_polite"); self.setc(cid, state="CLOSED", outcome="close_politely"); self.ev(sid, "CONVERSATION_CLOSED", "Customer declined re-attempt"); return self.flush(cid, out)
                else: return self.offtopic(c, sl, n, text, out)
            elif mode == "refused":
                if n["ret"] or n["no"]:
                    sl.update(action="rto", payload={}); self.setc(cid, mode="rto", state="AWAITING_CONFIRMATION", slots=json.dumps(sl)); c = self.conv(cid)
                    say("confirm_rto"); return self.flush(cid, out)
                elif n["date"] or n["slot"] or n["redeliver"]: mode = "reattempt"; switched = True
                else: return self.offtopic(c, sl, n, text, out)
            elif mode == "cod":
                if n["date"] or n["slot"]: mode = "reattempt"; switched = True
                elif n["prepaid"] or n["yes"]:
                    if "prepaid" not in config.brand_cfg(self.db.one("SELECT brand FROM shipments WHERE id=?", (sid,))["brand"])["allowed_actions"]:
                        say("prepaid_unavail"); self.setc(cid, mode="reattempt"); return self.flush(cid, out)
                    self.do(c, "prepaid", {}, out); return self.flush(cid, out)
                elif n["no"]: say("ask_when"); self.setc(cid, mode="reattempt"); return self.flush(cid, out)
                else: return self.offtopic(c, sl, n, text, out)
            if mode == "reattempt":
                if not (n["date"] or n["slot"] or n["date_err"]) and not switched:
                    return self.offtopic(c, sl, n, text, out)
                if n["date_err"]: say("bad_date")
                elif n["date"]: sl["date"] = n["date"].isoformat()
                if n["slot"]: sl["slot"] = n["slot"]
                if not (sl.get("date") and sl.get("slot")):
                    self.setc(cid, mode=mode, state="COLLECTING_INFORMATION", slots=json.dumps(sl)); c = self.conv(cid)
                    if not n["date_err"]: out.append(self.prompt(c, sl))
                    return self.flush(cid, out)
                pl = {"date": sl["date"], "slot": sl["slot"]}; sl.update(action="reattempt", payload=pl)
                d = dt.date.fromisoformat(pl["date"])
                self.setc(cid, mode=mode, state="AWAITING_CONFIRMATION", slots=json.dumps(sl)); self.ev(sid, "INFO_COLLECTED", "Re-attempt details collected")
                say("confirm_reattempt", date=d.strftime("%a, %d %b"), slot=pl["slot"]); return self.flush(cid, out)
            if mode == "address":
                got = nlu.parse_address(text, sl.get("asking") or self.missing(sl))
                if not got and not n["yes"] and not n["no"]: return self.offtopic(c, sl, n, text, out)
                sl.update({k: v for k, v in got.items() if v})
                if got.get("pincode"):
                    try: ok = self.tms_for(self.key_for(cid)).serviceable(got["pincode"])
                    except (TMSUncertain, TMSRejected): ok = None
                    if ok is False: say("unserviceable", pin=got["pincode"]); sl.pop("pincode", None)
                    elif ok is None: say("tms_fail"); sl.pop("pincode", None)
                m = self.missing(sl)
                if m:
                    sl["asking"] = m; self.setc(cid, mode="address", state="COLLECTING_INFORMATION", slots=json.dumps(sl))
                    if not (m == "pincode" and out): say("ask_" + m)
                    return self.flush(cid, out)
                pl = {k: sl[k] for k in ("house", "street", "landmark", "pincode")}; sl.update(action="address_update", payload=pl); sl.pop("asking", None)
                self.setc(cid, state="AWAITING_CONFIRMATION", slots=json.dumps(sl)); self.ev(sid, "INFO_COLLECTED", "Address details collected")
                say("confirm_address", addr=f"{pl['house']}, {pl['street']}, {pl['landmark']}, {pl['pincode']}"); return self.flush(cid, out)
            return self.flush(cid, out)
    def key_for(self, cid):
        r = self.db.one("SELECT v FROM sync_state WHERE k=?", (f"key:{cid}",)); return r["v"] if r else None
    def offtopic(self, c, sl, n, text, out):
        cid = c["id"]; cfgd = config.cfg()
        if cfgd["GEMINI_API_KEY"]:
            self.setc(cid, llm_calls=c["llm_calls"] + 1); intent = llm.classify(text, cfgd["GEMINI_API_KEY"])
            if intent in ("yes", "no", "return", "prepaid"):
                return self.handle_intent(c, intent, out)
        r = c["redirects"] + 1; self.setc(cid, redirects=r, outcome="redirect")
        if r >= 3:
            out.append(t(c["language"], "close_polite")); self.setc(cid, state="CLOSED"); return self.flush(cid, out)
        out.append(t(c["language"], "redirect")); out.append(self.prompt(c, sl)); return self.flush(cid, out)
    def handle_intent(self, c, intent, out):
        words = {"yes": "yes", "no": "no", "return": "return", "prepaid": "prepaid"}[intent]
        self.db.x("DELETE FROM messages WHERE id=(SELECT MAX(id) FROM messages WHERE conversation_id=? AND sender='customer')", (c["id"],))
        return self.handle(c["id"], words)
    def flush(self, cid, out):
        sent = []
        for m in out:
            if isinstance(m, tuple):
                self.db.x("INSERT INTO messages(conversation_id,sender,content,created_at) VALUES(?,?,?,?)", (cid, "agent", m[1], iso())); sent.append(m[1])
            elif m and self.send(cid, m): sent.append(m)
        return sent
    # ---------- validation + execution ----------
    def validate(self, action, payload, brand, tms):
        if action not in config.brand_cfg(brand)["allowed_actions"]: return "action not allowed for brand"
        if action == "reattempt":
            try: d = dt.date.fromisoformat(payload["date"])
            except Exception: return "bad date"
            if nlu.date_error(d, config.now().date()): return "date outside allowed window"
            if payload.get("slot") not in ("morning", "afternoon", "evening"): return "bad slot"
        if action == "address_update":
            if not all(payload.get(k) for k in ("house", "street", "landmark", "pincode")): return "incomplete address"
            if not tms.serviceable(payload["pincode"]): return "pincode not serviceable"
        return None
    def do(self, c, action, payload, out):
        cid, sid = c["id"], c["shipment_id"]; sh = self.db.one("SELECT * FROM shipments WHERE id=?", (sid,)); tms = self.tms_for(self.key_for(cid))
        self.setc(cid, state="VALIDATING")
        try: err = self.validate(action, payload, sh["brand"], tms)
        except (TMSUncertain, TMSRejected): err = "validation unavailable"
        oid = self.db.x("INSERT INTO outcomes(conversation_id,action,structured_payload,validation_status,execution_status,created_at) VALUES(?,?,?,?,?,?)", (cid, action, json.dumps({k: v for k, v in payload.items() if k not in ("house", "street", "landmark")}), "failed:" + err if err else "ok", "pending", iso()))
        self.ev(sid, "VALIDATION", "Validation " + ("failed: " + err if err else "completed"), {"action": action})
        if err:
            self.db.x("UPDATE outcomes SET execution_status='skipped' WHERE id=?", (oid,))
            self.setc(cid, state="HUMAN_TAKEOVER", needs_human=1); out.append(("ACK", t(c["language"], "tms_fail"))); return
        self.setc(cid, state="EXECUTING_TMS_ACTION")
        idem = f"{cid}-{action}-" + hashlib.sha1(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:12]
        row = self.db.one("SELECT * FROM tms_operations WHERE idempotency_key=?", (idem,))
        if not row: self.db.x("INSERT INTO tms_operations(shipment_id,operation_type,idempotency_key,request_status,result_status,created_at) VALUES(?,?,?,?,?,?)", (sid, action, idem, "pending", "unknown", iso()))
        self.ev(sid, "TMS_ATTEMPT", "TMS operation attempted", {"action": action})
        verified, link, status = False, None, "failed"
        try:
            tms.write(action, sh["awb"], payload, idem); status = "sent"
        except TMSUncertain: status = "uncertain"
        except TMSRejected as e: status = f"rejected:{e.code}"
        if status in ("sent", "uncertain"):
            try:
                s = tms.shipment(sh["awb"]); verified = verify_ok(action, payload, s); link = s.get("payment_link")
            except (TMSUncertain, TMSRejected): pass
            if status == "uncertain" and not verified:
                try: tms.write(action, sh["awb"], payload, idem); s = tms.shipment(sh["awb"]); verified = verify_ok(action, payload, s); link = s.get("payment_link")
                except (TMSUncertain, TMSRejected): pass
        self.db.x("UPDATE tms_operations SET request_status=?, result_status=? WHERE idempotency_key=?", (status, "verified" if verified else "unverified", idem))
        self.db.x("UPDATE outcomes SET execution_status=? WHERE id=?", ("verified" if verified else "failed", oid))
        if not verified:
            self.ev(sid, "TMS_RESULT", "TMS result NOT verified", {"action": action, "status": status})
            self.setc(cid, state="HUMAN_TAKEOVER", needs_human=1); out.append(("ACK", t(c["language"], "tms_fail"))); return
        self.ev(sid, "TMS_RESULT", "TMS result verified", {"action": action}); L = c["language"]
        if action == "opt_out":
            self.db.x("INSERT OR IGNORE INTO opt_outs(customer_reference,opted_out_at,source) VALUES(?,?,?)", (sh["customer_ref"], iso(), "STOP"))
            self.setc(cid, state="OPTED_OUT", outcome="opt_out", resolved_at=iso())
            out.append(("ACK", t(L, "done_stop"))); self.ev(sid, "OPTED_OUT", "Customer opted out"); return
        msg = {"reattempt": lambda: t(L, "done_reattempt", date=dt.date.fromisoformat(payload["date"]).strftime("%a, %d %b"), slot=payload["slot"]),
               "address_update": lambda: t(L, "done_address"), "rto": lambda: t(L, "done_rto"),
               "prepaid": lambda: t(L, "done_prepaid", link=link) if link else t(L, "done_prepaid_nolink")}[action]()
        out.append(msg); self.setc(cid, state="RESOLVED", outcome=OUTCOME_FOR[action], resolved_at=iso()); self.ev(sid, "RESOLVED", "Conversation resolved", {"outcome": action})
    # ---------- reminders ----------
    def tick(self, at=None):
        at = at or config.now(); mins = config.cfg()["REMINDER_MINUTES"]; n = 0
        for c in self.db.q("SELECT * FROM conversations WHERE state IN ('WAITING_FOR_CUSTOMER','COLLECTING_INFORMATION','CONTACTED')"):
            with lock(c["id"]):
                c = self.conv(c["id"])
                if c["state"] not in ("WAITING_FOR_CUSTOMER", "COLLECTING_INFORMATION", "CONTACTED") or not c["last_out_at"]: continue
                if c["last_in_at"] and c["last_in_at"] > c["last_out_at"]: continue
                if (at - dt.datetime.fromisoformat(c["last_out_at"])).total_seconds() < mins * 60: continue
                s = self.db.one("SELECT awb FROM shipments WHERE id=?", (c["shipment_id"],))
                if not c["reminder_sent"]:
                    self.setc(c["id"], reminder_sent=1)
                    if self.send(c["id"], t(c["language"], "reminder", awb=s["awb"])): n += 1; self.ev(c["shipment_id"], "REMINDER_SENT", "Reminder sent")
                else:
                    self.setc(c["id"], state="NO_REPLY", outcome="no_reply"); self.ev(c["shipment_id"], "NO_REPLY", "Closed as no reply")
        return n
    # ---------- human takeover ----------
    def takeover(self, cid, agent):
        with lock(cid):
            c = self.conv(cid)
            if c["state"] in TERMINAL - {"NO_REPLY"}: return False
            if c["state"] == "HUMAN_TAKEOVER" and c["assigned_agent"] not in (None, agent): return False
            self.setc(cid, state="HUMAN_TAKEOVER", assigned_agent=agent, taken_over=1, needs_human=0)
            self.ev(c["shipment_id"], "HUMAN_TAKEOVER", "Human took over"); return True
    def human_send(self, cid, agent, text):
        with lock(cid):
            c = self.conv(cid)
            if c["state"] != "HUMAN_TAKEOVER" or c["assigned_agent"] != agent: return False
            return self.send(cid, text, "human")
    def resume(self, cid):
        with lock(cid):
            c = self.conv(cid)
            if c["state"] != "HUMAN_TAKEOVER": return False
            self.setc(cid, state="WAITING_FOR_CUSTOMER", assigned_agent=None, needs_human=0); self.ev(c["shipment_id"], "AUTOMATION_RESUMED", "Automation resumed"); return True
    # ---------- analytics ----------
    def analytics(self):
        q = self.db.q; one = self.db.one
        total = one("SELECT COUNT(*) n FROM shipments")["n"]
        contacted = one("SELECT COUNT(DISTINCT conversation_id) n FROM messages WHERE sender IN ('agent','human')")["n"]
        active = one("SELECT COUNT(*) n FROM conversations WHERE state NOT IN ('RESOLVED','NO_REPLY','OPTED_OUT','CLOSED')")["n"]
        resolved = one("SELECT COUNT(*) n FROM conversations WHERE state='RESOLVED'")["n"]
        rescued = one("SELECT COUNT(DISTINCT shipment_id) n FROM tms_operations WHERE result_status='verified' AND operation_type IN ('reattempt','address_update','prepaid')")["n"]
        rto = one("SELECT COUNT(DISTINCT shipment_id) n FROM tms_operations WHERE result_status='verified' AND operation_type='rto'")["n"]
        pending = one("SELECT COUNT(*) n FROM conversations WHERE state='HUMAN_TAKEOVER' AND assigned_agent IS NULL")["n"]
        takeovers = one("SELECT COUNT(*) n FROM conversations WHERE taken_over=1")["n"]
        times = []
        for c in q("SELECT created_at,resolved_at FROM conversations WHERE state='RESOLVED' AND resolved_at IS NOT NULL"):
            times.append((dt.datetime.fromisoformat(c["resolved_at"]) - dt.datetime.fromisoformat(c["created_at"])).total_seconds() / 60)
        calls = one("SELECT COALESCE(SUM(llm_calls),0) n FROM conversations")["n"]
        dist = lambda col, tbl="conversations": {r["k"] or "none": r["n"] for r in q(f"SELECT {col} k, COUNT(*) n FROM {tbl} GROUP BY {col}")}
        return dict(total_ndr=total, contacted=contacted, active=active, resolved=resolved, rescued=rescued,
                    rescued_pct_of_contacted=round(100 * rescued / contacted, 1) if contacted else None, pending_human=pending, rto_confirmed=rto,
                    avg_resolution_min=round(statistics.mean(times), 1) if times else None, median_resolution_min=round(statistics.median(times), 1) if times else None,
                    human_takeover_rate_pct=round(100 * takeovers / contacted, 1) if contacted else None,
                    est_cost_per_rescued_inr=round(calls * config.cfg()["COST_PER_LLM_CALL_INR"] / rescued, 2) if rescued else None,
                    outcome_distribution=dist("outcome"), reason_distribution=dist("reason_code", "shipments"), language_distribution=dist("language"),
                    definitions=dict(rescued="shipments with a verified-in-TMS reattempt/address/prepaid operation", rescued_pct="rescued / contacted", cost="LLM calls x COST_PER_LLM_CALL_INR / rescued"))
