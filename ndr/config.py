import os, datetime as dt
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
def env(k, d=None): return os.environ.get(k, d)
def now():
    f = env("FAKE_NOW")
    return dt.datetime.fromisoformat(f).replace(tzinfo=IST) if f else dt.datetime.now(IST)
def cfg():
    return dict(
        DB_PATH=env("DB_PATH", "ndr.db"),
        TMS_BASE_URL=env("TMS_BASE_URL", "http://127.0.0.1:9100"),
        TMS_API_KEY=env("TMS_API_KEY", "test-key"),
        TMS_RATE_PER_MIN=int(env("TMS_RATE_PER_MIN", "28")),
        OPS_TOKEN=env("OPS_TOKEN", "change-me"),
        EVAL_ENDPOINTS_ENABLED=env("EVAL_ENDPOINTS_ENABLED", "true").lower() == "true",
        POLL_SECONDS=int(env("POLL_SECONDS", "60")),
        REMINDER_MINUTES=int(env("REMINDER_MINUTES", "60")),
        GEMINI_API_KEY=env("GEMINI_API_KEY", ""),
        COST_PER_LLM_CALL_INR=float(env("COST_PER_LLM_CALL_INR", "0.05")),
        PORT=int(env("PORT", "8000")),
    )
# brand config: tone / languages / allowed actions (backend-enforced)
DEFAULT_BRAND = {"languages": ["en", "hi", "hing", "ta"],
                 "allowed_actions": ["reattempt", "address_update", "prepaid", "rto", "opt_out"]}
BRANDS = {}  # e.g. {"Acme": {"allowed_actions": ["reattempt","rto","opt_out"]}}
def brand_cfg(b): return {**DEFAULT_BRAND, **BRANDS.get(b, {})}
