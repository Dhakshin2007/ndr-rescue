import json, re, urllib.request
def classify(text, key):
    masked = re.sub(r"\d", "#", text)[:300]
    prompt = ("Classify this delivery-chat customer message into exactly one of: yes, no, return, prepaid, other. "
              'Reply JSON {"intent": "..."} only. Message: ' + masked)
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}
    try:
        req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={key}",
                                     data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        d = json.loads(urllib.request.urlopen(req, timeout=8).read())
        i = json.loads(d["candidates"][0]["content"]["parts"][0]["text"]).get("intent")
        return i if i in ("yes", "no", "return", "prepaid", "other") else None
    except Exception: return None
