import sqlite3, threading, json
SCHEMA = """
CREATE TABLE IF NOT EXISTS shipments(id INTEGER PRIMARY KEY, awb TEXT, ndr_id TEXT UNIQUE, brand TEXT, reason_code TEXT,
 payment_mode TEXT, status TEXT, customer_ref TEXT, pincode TEXT, ndr_at TEXT, created_at TEXT, updated_at TEXT);
CREATE INDEX IF NOT EXISTS ix_ship_awb ON shipments(awb);
CREATE TABLE IF NOT EXISTS conversations(id INTEGER PRIMARY KEY, shipment_id INTEGER UNIQUE, awb TEXT, language TEXT,
 state TEXT, mode TEXT, slots TEXT DEFAULT '{}', outcome TEXT, assigned_agent TEXT, needs_human INTEGER DEFAULT 0,
 taken_over INTEGER DEFAULT 0, reminder_sent INTEGER DEFAULT 0, redirects INTEGER DEFAULT 0, llm_calls INTEGER DEFAULT 0,
 last_out_at TEXT, last_in_at TEXT, created_at TEXT, resolved_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, conversation_id INTEGER, sender TEXT, content TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_msg_conv ON messages(conversation_id);
CREATE TABLE IF NOT EXISTS outcomes(id INTEGER PRIMARY KEY, conversation_id INTEGER, action TEXT, structured_payload TEXT,
 validation_status TEXT, execution_status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS shipment_events(id INTEGER PRIMARY KEY, shipment_id INTEGER, event_type TEXT, event_description TEXT,
 safe_metadata TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_ev_ship ON shipment_events(shipment_id, id);
CREATE TABLE IF NOT EXISTS tms_operations(id INTEGER PRIMARY KEY, shipment_id INTEGER, operation_type TEXT,
 idempotency_key TEXT UNIQUE, request_status TEXT, result_status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS opt_outs(id INTEGER PRIMARY KEY, customer_reference TEXT UNIQUE, opted_out_at TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS sync_state(k TEXT PRIMARY KEY, v TEXT);
"""
class DB:
    def __init__(self, path):
        self.c = sqlite3.connect(path, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.l = threading.RLock()
        with self.l: self.c.executescript(SCHEMA); self.c.commit()
    def q(self, sql, a=()):
        with self.l: return [dict(r) for r in self.c.execute(sql, a).fetchall()]
    def one(self, sql, a=()):
        r = self.q(sql, a); return r[0] if r else None
    def x(self, sql, a=()):
        with self.l:
            cur = self.c.execute(sql, a); self.c.commit(); return cur.lastrowid
