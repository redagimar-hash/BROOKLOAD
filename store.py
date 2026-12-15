"""Tiny SQLite store: stats, settings, contact messages. No IPs are stored."""
import hashlib, json, os, secrets, sqlite3, threading, time
import config

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA, exist_ok=True)
_db = sqlite3.connect(os.path.join(DATA, "brook.db"), check_same_thread=False)
_db.row_factory = sqlite3.Row
_lock = threading.Lock()

for stmt in (
    "CREATE TABLE IF NOT EXISTS downloads(id INTEGER PRIMARY KEY, ts INTEGER, day TEXT, hour INTEGER, platform TEXT, fmt TEXT, quality TEXT, ok INTEGER, err TEXT, detail TEXT, title TEXT, size INTEGER)",
    "CREATE TABLE IF NOT EXISTS visits(day TEXT, vid TEXT, PRIMARY KEY(day, vid))",
    "CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT)",
    "CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, ts INTEGER, name TEXT, email TEXT, message TEXT)",
):
    _db.execute(stmt)
_db.commit()


def _key():
    p = os.path.join(DATA, "secret.key")
    if not os.path.exists(p):
        open(p, "w").write(secrets.token_hex(32))
    return open(p).read().strip()


SECRET = _key()


def run(sql, args=()):
    with _lock:
        cur = _db.execute(sql, args)
        _db.commit()
        return cur.lastrowid


def rows(sql, args=()):
    with _lock:
        return [dict(r) for r in _db.execute(sql, args).fetchall()]


def one(sql, args=(), default=0):
    r = rows(sql, args)
    return list(r[0].values())[0] if r and list(r[0].values())[0] is not None else default


# ---------------- settings ----------------
def defaults():
    return {
        "site_name": config.SITE_NAME, "tiktok1": config.TIKTOK_1_URL, "tiktok2": config.TIKTOK_2_URL,
        "instagram": config.INSTAGRAM_URL, "contact_email": config.CONTACT_EMAIL,
        "ads_enabled": config.ADS_ENABLED, "ad_left": config.AD_LEFT_HTML, "ad_right": config.AD_RIGHT_HTML,
        "ad_middle": config.AD_MIDDLE_HTML, "ad_bottom": config.AD_BOTTOM_HTML,
        "max_minutes": config.MAX_MINUTES, "rate_limit": config.RATE_LIMIT,
        "platforms": {k: v["enabled"] for k, v in config.PLATFORMS.items()},
    }


def settings():
    s = defaults()
    saved = rows("SELECT v FROM settings WHERE k='site'")
    if saved:
        try:
            data = json.loads(saved[0]["v"])
            plats = data.pop("platforms", {})
            s.update({k: v for k, v in data.items() if k in s})
            s["platforms"] = {k: bool(plats.get(k, s["platforms"][k])) for k in s["platforms"]}
        except Exception:
            pass
    return s


def save_settings(new):
    cur = settings()
    allowed = defaults()
    for k, v in new.items():
        if k not in allowed:
            continue
        if k == "platforms" and isinstance(v, dict):
            cur["platforms"] = {p: bool(v.get(p, cur["platforms"][p])) for p in cur["platforms"]}
        elif isinstance(allowed[k], bool):
            cur[k] = bool(v)
        elif isinstance(allowed[k], int):
            try: cur[k] = max(1, int(v))
            except Exception: pass
        else:
            cur[k] = str(v)[:5000]
    run("INSERT INTO settings(k,v) VALUES('site',?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (json.dumps(cur),))
    return cur


# ---------------- analytics (no personal data) ----------------
def today():
    return time.strftime("%Y-%m-%d")


def visit(ip, ua):
    vid = hashlib.sha256((SECRET + ip + ua + today()).encode()).hexdigest()[:20]
    run("INSERT OR IGNORE INTO visits(day, vid) VALUES(?,?)", (today(), vid))


def log_download(platform, fmt, quality, ok, err="", detail="", title="", size=0):
    now = time.time()
    run("INSERT INTO downloads(ts,day,hour,platform,fmt,quality,ok,err,detail,title,size) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (int(now), time.strftime("%Y-%m-%d", time.localtime(now)), int(time.strftime("%H", time.localtime(now))),
         platform, fmt, str(quality), 1 if ok else 0, err, (detail or "")[:400], (title or "")[:120], int(size or 0)))


def days_back(n):
    return [time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * i)) for i in range(n - 1, -1, -1)]


def daily(n):
    d = {r["day"]: r for r in rows("SELECT day, SUM(ok) ok, SUM(1-ok) failed FROM downloads WHERE day>=? GROUP BY day", (days_back(n)[0],))}
    return [{"day": x, "ok": int((d.get(x) or {}).get("ok") or 0), "failed": int((d.get(x) or {}).get("failed") or 0)} for x in days_back(n)]


def public_stats():
    plats = [k for k, v in settings()["platforms"].items() if v]
    return {
        "total": one("SELECT COUNT(*) FROM downloads WHERE ok=1"),
        "today": one("SELECT COUNT(*) FROM downloads WHERE ok=1 AND day=?", (today(),)),
        "platforms": len(plats), "platform_names": plats,
        "visits": one("SELECT COUNT(*) FROM visits"),
        "daily": [{"day": d["day"], "n": d["ok"]} for d in daily(7)],
    }
