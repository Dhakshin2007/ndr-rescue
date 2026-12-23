import re, datetime as dt
def has(t, words):
    for w_ in words:
        if w_.isascii():
            if re.search(r"(?<![a-z0-9])" + re.escape(w_) + r"(?![a-z0-9])", t): return True
        elif w_ in t: return True
    return False
STOP = ["stop", "unsubscribe", "opt out", "optout", "dont message", "don't message", "do not message", "mat bhejo", "message mat", "மெசேஜ் அனுப்பாதீர்கள்", "நிறுத்து", "रोकिए संदेश"]
ABUSE = ["idiot", "idiots", "stupid", "fuck", "fucking", "bastard", "shit", "bc", "mc", "chutiya", "madarchod", "bhenchod", "harami", "useless", "moron", "go to hell", "worst company", "pagal", "bekaar", "bekar", "bakwas", "dimaag mat", "கெட்ட வார்த்தை", "முட்டாள்", "பயனற்ற", "தொல்லை", "मूर्ख", "बेवकूफ", "बेकार", "परेशान मत"]
GREET = ["hi", "hii", "hiii", "hello", "helo", "hey", "namaste", "vanakkam", "नमस्ते", "வணக்கம்", "good morning", "good afternoon", "good evening"]
OFFTOPIC = ["cricket", "score", "match", "jeeta", "weather", "capital", "joke", "movie", "song", "news", "मैच", "जीता", "क्रिकेट", "மேட்ச்", "ஜெயித்தார்", "கிரிக்கெட்"]
DISC = ["discount", "refund", "cashback", "coupon", "compensation", "paisa wapas", "paise wapas", "रिफंड", "छूट", "डिस्काउंट", "தள்ளுபடி", "ரீஃபண்ட்", "பணம் திரும்ப"]
YES = ["yes", "y", "yeah", "yep", "ok", "okay", "confirm", "confirmed", "sure", "haan", "han", "haa", "sahi", "theek", "thik", "ji", "correct", "हाँ", "हां", "ठीक", "जी", "सही", "ஆம்", "சரி", "ஓகே"]
NO = ["no", "nope", "nahi", "nahin", "cancel", "dont", "don't", "not now", "नहीं", "नही", "வேண்டாம்", "இல்லை", "வேணாம்"]
PREPAID = ["prepaid", "pay online", "online pay", "online payment", "upi", "pay link", "payment link", "link", "ऑनलाइन", "प्रीपेड", "ஆன்லை", "பிரீபெய்டு", "லிங்க்"]
RETURN = ["return", "send back", "wapas", "rto", "cancel order", "dont want", "don't want", "nahi chahiye", "नहीं चाहिए", "वापस", "रिटर्न", "திருப்பி", "வேண்டாம்", "ரத்து", "ஆர்டர் செய்யவில்லை"]
REDELIVER = ["deliver again", "deliver it again", "redeliver", "re-deliver", "reattempt", "re-attempt", "reschedule", "re-schedule", "send again", "deliver", "dobara deliver", "dobara bhejo", "phir se bhejo", "दोबारा डिलीवर", "दोबारा भेजो", "மீண்டும் டெலிவரி"]
HING = ["kal", "aaj", "nahi", "nahin", "haan", "hai", "hain", "mujhe", "bhejo", "shaam", "subah", "dopahar", "kripya", "karo", "kijiye", "chahiye", "mera", "abhi", "parso", "paas", "ghar", "bhai", "theek", "kab"]
SLOTS = {"morning": ["morning", "subah", "सुबह", "காலை"], "afternoon": ["afternoon", "noon", "dopahar", "दोपहर", "மதியம்"], "evening": ["evening", "shaam", "sham", "शाम", "மாலை"]}
WD = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
WD3 = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
def detect_lang(t, prev):
    if re.search("[\u0B80-\u0BFF]", t): return "ta"
    if re.search("[\u0900-\u097F]", t): return "hi"
    if has(t.lower(), HING): return "hing"
    return prev or "en"
def parse_date(t, today):
    t = t.lower(); d = None
    if has(t, ["day after", "parso", "परसों", "நாளை மறுநாள்", "நாளைமறுநாள்"]): d = today + dt.timedelta(2)
    elif has(t, ["tomorrow", "tmrw", "tmr", "kal", "कल", "நாளை"]): d = today + dt.timedelta(1)
    elif has(t, ["today", "aaj", "आज", "இன்று"]): d = today
    if d is None:
        for i, n in enumerate(WD):
            if has(t, [n, WD3[i]]):
                d = today + dt.timedelta((i - today.weekday()) % 7); break
    if d is None:
        m = re.search(r"(?<!\d)(\d{1,2})\s*[/-]\s*(\d{1,2})(?:\s*[/-]\s*(\d{2,4}))?(?!\d)", t)
        if m:
            try:
                y = int(m.group(3)) if m.group(3) else today.year; y += 2000 if y < 100 else 0
                d = dt.date(y, int(m.group(2)), int(m.group(1)))
            except ValueError: return None, "invalid"
    if d is None:
        m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s*)?(" + "|".join(MON) + r")", t) or None
        m2 = re.search(r"(" + "|".join(MON) + r")[a-z]*\s*(\d{1,2})(?!\d)", t)
        try:
            if m: d = dt.date(today.year, MON.index(m.group(2)) + 1, int(m.group(1)))
            elif m2: d = dt.date(today.year, MON.index(m2.group(1)) + 1, int(m2.group(2)))
        except ValueError: return None, "invalid"
    if d is None: return None, None
    return d, date_error(d, today)
def date_error(d, today):
    if d < today or d > today + dt.timedelta(3): return "window"
    if d.weekday() == 6: return "sunday"
    return None
def parse_slot(t):
    t = t.lower()
    for k, v in SLOTS.items():
        if has(t, v): return k
def parse_address(text, asking=None):
    out = {}; t = text.strip()
    m = re.search(r"(?<!\d)[1-9]\d{5}(?!\d)", t)
    if m: out["pincode"] = m.group(0); t = t.replace(m.group(0), " ")
    # Remove common pincode label words left dangling
    t = re.sub(r"\b(?:pincode|pin\s*code|pin)\b\s*[:\-]?", " ", t, flags=re.I)
    t = re.sub(r"(?:பின்கோடு|पिनकोड|पिन)\s*[:\-]?", " ", t)
    # Strip trailing/inline landmark phrases in en/hing/hi/ta
    for pat in (
        r"(?:landmark\s*[:\-]?\s*|near\s+|opp(?:osite)?\.?\s+|behind\s+|beside\s+|next to\s+)([^,\n]+)",
        r"([^,\n]+?)\s+(?:ke\s+paas|के\s+पास|அருகில்)",
    ):
        lm = re.search(pat, t, re.I)
        if lm:
            out["landmark"] = lm.group(1).strip(" ,.")
            t = t.replace(lm.group(0), " ")
            break
    # Strip common lead-in sentences before the actual address
    t = re.sub(r"^[^,\n]*?(?:it is|full address\s*:|address\s*(?:is|hai|galat hai)\s*[.:]?|missing\s*(?:tha|hai)?\s*[.:]?|முகவரி\s*தவறு\s*[.:]?|पता\s*गलत\s*है\s*[.:]?)\s*", "", t, flags=re.I)
    parts = [p.strip(" .,:-") for p in re.split(r"[,\n]", t) if p.strip(" .,:-")]
    if asking in ("house", "street", "landmark") and asking not in out and parts and len(parts) == 1 and not out.get("pincode"):
        out[asking] = parts[0]; return out
    if asking == "landmark" and "landmark" not in out and parts and not out.get("pincode"): out["landmark"] = " ".join(parts); return out
    if parts:
        if re.search(r"\d", parts[0]) and len(parts[0]) <= 35: out["house"] = parts[0]; parts = parts[1:]
        if parts: out["street"] = ", ".join(parts)
    elif asking == "pincode": pass
    return out
def analyze(text, today):
    t = text.lower().strip()
    off = has(t, OFFTOPIC)
    d, derr = (None, None) if off else parse_date(text, today)
    s = None if off else parse_slot(text)
    n = dict(stop=has(t, STOP) or t in ("stop", "stop."), abuse=has(t, ABUSE), discount=has(t, DISC), date=d, date_err=derr, slot=s,
             prepaid=has(t, PREPAID), ret=has(t, RETURN), redeliver=has(t, REDELIVER), offtopic=off,
             greet=has(t, GREET) and len(t.split()) <= 3)
    n["no"] = has(t, NO)
    n["yes"] = has(t, YES) and not n["no"] and not off
    return n
