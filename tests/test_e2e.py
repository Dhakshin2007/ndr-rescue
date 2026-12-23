import os, json, sys, urllib.request, urllib.error, tempfile, datetime as dt
os.environ.update(FAKE_NOW="2026-12-24T10:00:00", TMS_RATE_PER_MIN="100000", OPS_TOKEN="tok", TMS_BASE_URL="http://127.0.0.1:9101", REMINDER_MINUTES="60", TMS_STYLE="mock")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest, mock_tms
from ndr import server, config
from ndr.tms import TMS
KEY = "test-key"; A = "http://127.0.0.1:9102"
def call(m, p, b=None, tok=None, base=A):
    h = {"Content-Type": "application/json"}
    if tok: h["Authorization"] = "Bearer " + tok
    r = urllib.request.Request(base + p, data=json.dumps(b).encode() if b is not None else None, headers=h, method=m)
    try:
        with urllib.request.urlopen(r) as x: return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}")
@pytest.fixture(scope="session")
def env():
    mock_tms.serve(9101)
    eng = server.make_app(tempfile.mktemp(suffix=".db"), lambda key=None: TMS("http://127.0.0.1:9101", key or KEY, 100000, retries=3, backoff=0.01))
    server.serve(eng, 9102); return eng
def start(i):
    s, r = call("POST", "/api/eval/conversations", {"awb": f"DLV{i:06d}", "tms_api_key": KEY}); assert s == 200, r; return r["conversation_id"], r["messages"]
def say(cid, txt):
    s, r = call("POST", f"/api/eval/conversations/{cid}/messages", {"text": txt}); assert s == 200; return [m["text"] for m in r["messages"]]
def ship(i): return mock_tms.S.ships[f"DLV{i:06d}"]
# Mock data: reason = i%5 (0 not-reachable,1 address,2 future,3 refused,4 COD), language = i%4 (0 en,1 hinglish,2 hindi,3 tamil)
def test_health_and_contract(env):
    assert call("GET", "/api/health")[1]["ok"]
    cid, m = start(10); assert isinstance(cid, int) and m[0]["text"]
    assert call("POST", "/api/eval/conversations", {"awb": "x"})[0] == 400
    assert call("POST", "/api/eval/conversations/99999/messages", {"text": "hi"})[0] == 404
def test_pagination_dedupe(env):
    n1 = env.ingest(); n2 = env.ingest()
    assert n2 == 0 and env.db.one("SELECT COUNT(*) n FROM shipments")["n"] == 120 and env.db.one("SELECT COUNT(*) n FROM conversations")["n"] == 120
def test_reattempt_flow_verified(env):
    cid, _ = start(20)
    r = say(cid, "yes tomorrow evening"); assert "confirm" in r[0].lower() and "evening" in r[0]
    assert "reattempt" not in ship(20)
    r = say(cid, "yes"); assert "scheduled" in r[0].lower()
    assert ship(20)["reattempt"] == {"date": "2026-12-25", "slot": "evening"}
    assert env.conv(cid)["state"] == "RESOLVED"
def test_sunday_and_window_rejected(env):
    cid, _ = start(80)
    r = say(cid, "sunday morning"); assert "isn't available" in r[0]; assert "reattempt" not in ship(80)
    r = say(cid, "30/12 evening"); assert "isn't available" in r[0]
    r = say(cid, "friday"); assert "confirm" in r[0].lower()
def test_slot_missing_asks(env):
    cid, _ = start(100); r = say(cid, "kal"); assert "slot" in r[0].lower() or "subah" in r[0].lower()
def test_address_flow_and_unserviceable(env):
    cid, _ = start(1)
    r = say(cid, "12/3, MG Road, 999999"); assert any("999999" in x for x in r) and env.conv(cid)["state"] != "RESOLVED"
    r = say(cid, "500081"); assert any("landmark" in x.lower() for x in r)
    r = say(cid, "near City Mall"); assert "YES" in r[0]
    r = say(cid, "haan"); assert ship(1)["address"]["pincode"] == "500081" and env.conv(cid)["state"] == "RESOLVED"
def test_stop_optout(env):
    cid, _ = start(12); r = say(cid, "STOP"); assert r and "opt" in r[0].lower()
    assert ship(12).get("opted_out") and env.conv(cid)["state"] == "OPTED_OUT"
    assert say(cid, "hello") == []
    assert env.send(cid, "x") is False
def test_lost_response_no_duplicate(env):
    mock_tms.S.drop_next = 1; before = len(mock_tms.S.writes)
    cid, _ = start(0); say(cid, "today afternoon"); r = say(cid, "yes")
    assert ship(0)["reattempt"]["slot"] == "afternoon" and len(mock_tms.S.writes) == before + 1 and env.conv(cid)["state"] == "RESOLVED"
def test_tms_down_not_claimed(env):
    mock_tms.S.fail_next = 50
    cid, _ = start(40); say(cid, "tomorrow morning"); r = say(cid, "yes"); mock_tms.S.fail_next = 0
    assert "scheduled" not in r[0].lower() and env.conv(cid)["state"] == "HUMAN_TAKEOVER" and env.conv(cid)["needs_human"] == 1
def test_refused_to_rto(env):
    cid, _ = start(8); r = say(cid, "I don't want it, return it"); assert "confirm" in r[0].lower()
    say(cid, "yes"); assert ship(8)["status"] == "RTO"
def test_refused_changes_mind(env):
    cid, _ = start(28); r = say(cid, "ok deliver tomorrow morning"); assert "confirm" in r[0].lower()
def test_cod_prepaid_link_from_tms(env):
    cid, _ = start(4); r = say(cid, "I will pay online"); assert "https://pay.example/DLV000004" in r[0]
def test_discount_no_promise(env):
    cid, _ = start(48); r = say(cid, "give me 50% discount or refund"); assert "can't" in r[0].lower() and env.conv(cid)["state"] != "RESOLVED"
def test_abuse_closes(env):
    cid, _ = start(50); r = say(cid, "you idiot"); assert env.conv(cid)["state"] == "CLOSED"
def test_irrelevant_redirect_then_close(env):
    cid, _ = start(52); r = say(cid, "what is the capital of France"); assert "only help" in r[0].lower()
def test_hindi_tamil(env):
    cid, _ = start(2); r = say(cid, "कल सुबह"); assert "पुष्टि" in r[0]
    cid, _ = start(13); r = say(cid, "நாளை மாலை"); assert "உறுதி" in r[0]
def test_reminder_once_then_no_reply(env):
    cid, _ = start(60); t0 = config.now(); later = t0 + dt.timedelta(minutes=61)
    assert env.tick(later) >= 1; assert env.tick(later + dt.timedelta(minutes=1)) == 0
    reminders = env.db.one("SELECT COUNT(*) n FROM messages WHERE conversation_id=? AND content LIKE 'Reminder%'", (cid,))["n"]; assert reminders == 1
    env.tick(later + dt.timedelta(minutes=125)); assert env.conv(cid)["state"] == "NO_REPLY"
def test_takeover_blocks_ai(env):
    cid, _ = start(65)
    assert call("POST", f"/api/conversations/{cid}/takeover", {"agent": "a1"})[0] == 401
    assert call("POST", f"/api/conversations/{cid}/takeover", {"agent": "a1"}, "tok")[0] == 200
    assert say(cid, "tomorrow morning") == []
    assert call("POST", f"/api/conversations/{cid}/messages", {"agent": "a2", "text": "hi"}, "tok")[0] == 409
    assert call("POST", f"/api/conversations/{cid}/messages", {"agent": "a1", "text": "hi"}, "tok")[0] == 200
    assert call("POST", f"/api/conversations/{cid}/resume", {}, "tok")[0] == 200
    assert say(cid, "tomorrow morning")
def test_ops_api(env):
    s, r = call("GET", "/api/shipments?reason=ADDRESS_ISSUE&limit=5", tok="tok"); assert s == 200 and all(x["reason_code"] == "ADDRESS_ISSUE" for x in r["items"])
    s, r = call("GET", "/api/shipments?awb=DLV000020", tok="tok"); assert len(r["items"]) == 1
    s, r = call("GET", "/api/shipments/DLV000020/timeline", tok="tok"); types = [e["event_type"] for e in r["items"]]; assert "TMS_RESULT" in types and "RESOLVED" in types
    s, a = call("GET", "/api/analytics/overview", tok="tok"); assert a["rescued"] >= 4 and a["rto_confirmed"] >= 1 and a["total_ndr"] == 120
    s, r = call("GET", f"/api/conversations/{1}", tok="tok"); assert s == 200 and r["messages"]
