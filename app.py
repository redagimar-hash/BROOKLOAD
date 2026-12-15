import hmac, os, time
from collections import defaultdict, deque
from functools import wraps

from flask import Flask, jsonify, request, send_file, send_from_directory, session, Response

import config
import jobs
import store
import ytdl

app = Flask(__name__, static_folder="static", static_url_path="/static")
app.secret_key = store.SECRET
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", PERMANENT_SESSION_LIFETIME=8 * 3600,
                  MAX_CONTENT_LENGTH=64 * 1024)
hits = defaultdict(deque)


# ---------------- helpers ----------------
def client_ip():
    ip = request.remote_addr or ""
    if ip in ("127.0.0.1", "::1"):  # behind a local tunnel/proxy: trust forwarded headers
        fwd = request.headers.get("CF-Connecting-IP") or request.headers.get("X-Forwarded-For", "")
        ip = fwd.split(",")[0].strip() or ip
    return ip


def limited(bucket, limit, window):
    now, q = time.time(), hits[(bucket, client_ip())]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


def err(code, status, **extra):
    return jsonify(code=code, error=code, **extra), status


def body():
    return request.get_json(silent=True) or {}


def check_url(url):
    """returns (platform, None) or (None, (code, status))"""
    plat = ytdl.platform_of(url)
    if not plat:
        return None, ("unsupported", 400)
    if not ytdl.platform_enabled(plat):
        return None, ("disabled", 400)
    return plat, None


@app.errorhandler(Exception)
def on_error(e):
    import traceback
    traceback.print_exc()
    code = getattr(e, "code", None)
    if isinstance(code, int) and 400 <= code < 500:
        return err("bad", code)
    return err("server", 500)


# ---------------- pages ----------------
@app.get("/")
def index():
    return send_from_directory("static", "index.html")


@app.get("/page/<name>")
def page(name):
    return send_from_directory("static", "legal.html")


@app.get("/admin")
def admin_page():
    return send_from_directory("static", "admin.html")


@app.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /admin\nSitemap: {request.url_root}sitemap.xml\n", mimetype="text/plain")


@app.get("/sitemap.xml")
def sitemap():
    base = request.url_root.rstrip("/")
    urls = [base + "/"] + [f"{base}/page/{p}" for p in ("about", "privacy", "terms")]
    xml = '<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + \
          "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>"
    return Response(xml, mimetype="application/xml")


# ---------------- public API ----------------
@app.get("/api/config")
def api_config():
    s = store.settings()
    try:
        store.visit(client_ip(), request.headers.get("User-Agent", ""))
    except Exception:
        pass
    return jsonify(name=s["site_name"], tiktok1=s["tiktok1"], tiktok2=s["tiktok2"], instagram=s["instagram"],
                   contact_email=s["contact_email"], ads_enabled=s["ads_enabled"],
                   ads={"left": s["ad_left"], "right": s["ad_right"], "middle": s["ad_middle"], "bottom": s["ad_bottom"]},
                   platforms=[k for k, v in s["platforms"].items() if v], max_minutes=s["max_minutes"])


@app.get("/api/stats")
def api_stats():
    return jsonify(store.public_stats())


@app.post("/api/info")
def api_info():
    url = ytdl.normalize(str(body().get("url", "")).strip()[:2000])
    plat, bad = check_url(url)
    if bad:
        return err(*bad)
    if limited("info", 40, config.RATE_WINDOW_SECONDS):
        return err("busy", 429)
    try:
        data = ytdl.info_for(url)
    except Exception as e:
        return err(ytdl.explain(e), 422)
    limit = store.settings()["max_minutes"]
    if (data.get("duration") or 0) > limit * 60:
        return err("toolong", 413, max=limit)
    return jsonify(platform=plat, **data)


@app.post("/api/download/start")
def dl_start():
    b = body()
    url, fmt = ytdl.normalize(str(b.get("url", "")).strip()[:2000]), b.get("format", "mp4")
    plat, bad = check_url(url)
    if bad:
        return err(*bad)
    if fmt not in ("mp4", "mp3"):
        return err("bad", 400)
    if limited("dl", store.settings()["rate_limit"], config.RATE_WINDOW_SECONDS):
        return err("busy", 429)
    if jobs.active_count() >= config.MAX_CONCURRENT_JOBS:
        return err("busy", 429)
    return jsonify(job=jobs.start(url, fmt, b.get("quality", "best"), plat))


@app.get("/api/download/status/<jid>")
def dl_status(jid):
    j = jobs.JOBS.get(jid)
    return jsonify(jobs.public(j)) if j else err("gone", 404)


@app.post("/api/download/cancel/<jid>")
def dl_cancel(jid):
    return jsonify(ok=jobs.cancel(jid))


@app.post("/api/download/pause/<jid>")
def dl_pause(jid):
    return jsonify(ok=jobs.pause(jid))


@app.post("/api/download/resume/<jid>")
def dl_resume(jid):
    if jobs.active_count() >= config.MAX_CONCURRENT_JOBS:
        return err("busy", 429)
    return jsonify(ok=jobs.resume(jid))


@app.get("/api/download/file/<jid>")
def dl_file(jid):
    j = jobs.JOBS.get(jid)
    if not j or j["status"] != "done" or not j["file"] or not os.path.exists(j["file"]):
        return err("gone", 404)
    return send_file(j["file"], as_attachment=True, download_name=j["filename"])


@app.post("/api/contact")
def contact():
    b = body()
    name, email, msg = str(b.get("name", ""))[:80].strip(), str(b.get("email", ""))[:120].strip(), str(b.get("message", ""))[:2000].strip()
    if len(msg) < 5 or ("@" not in email and email):
        return err("bad", 400)
    if limited("contact", 3, 3600):
        return err("busy", 429)
    store.run("INSERT INTO messages(ts,name,email,message) VALUES(?,?,?,?)", (int(time.time()), name, email, msg))
    return jsonify(ok=True)


# ---------------- admin ----------------
@app.before_request
def csrf_guard():
    if request.method == "POST" and request.path.startswith("/admin/api") and request.headers.get("X-Requested-With") != "fetch":
        return err("csrf", 403)


def admin_only(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("admin"):
            return err("auth", 401)
        return f(*a, **k)
    return w


@app.post("/admin/api/login")
def admin_login():
    if not config.ADMIN_PASSWORD:
        return err("disabled", 403)
    if limited("login", 5, 600):
        return err("busy", 429)
    pw = str(body().get("password", ""))
    if hmac.compare_digest(pw.encode(), config.ADMIN_PASSWORD.encode()):
        session.clear()
        session["admin"] = True
        session.permanent = True
        return jsonify(ok=True)
    time.sleep(0.8)
    return err("wrong", 401)


@app.post("/admin/api/logout")
def admin_logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/admin/api/me")
def admin_me():
    return jsonify(admin=bool(session.get("admin")), enabled=bool(config.ADMIN_PASSWORD))


@app.get("/admin/api/overview")
@admin_only
def admin_overview():
    t = store.today()
    month = t[:7]
    return jsonify(
        total=store.one("SELECT COUNT(*) FROM downloads WHERE ok=1"),
        failed=store.one("SELECT COUNT(*) FROM downloads WHERE ok=0"),
        today=store.one("SELECT COUNT(*) FROM downloads WHERE ok=1 AND day=?", (t,)),
        month=store.one("SELECT COUNT(*) FROM downloads WHERE ok=1 AND substr(day,1,7)=?", (month,)),
        visits=store.one("SELECT COUNT(*) FROM visits"),
        visits_today=store.one("SELECT COUNT(*) FROM visits WHERE day=?", (t,)),
        bytes=store.one("SELECT SUM(size) FROM downloads WHERE ok=1"),
        daily=store.daily(14),
        monthly=store.rows("SELECT substr(day,1,7) m, SUM(ok) ok, SUM(1-ok) failed FROM downloads GROUP BY m ORDER BY m DESC LIMIT 6")[::-1],
        active=jobs.active_count())


@app.get("/admin/api/activity")
@admin_only
def admin_activity():
    q = lambda col: store.rows(f"SELECT {col} k, COUNT(*) n FROM downloads WHERE ok=1 GROUP BY {col} ORDER BY n DESC LIMIT 12")
    hours = {r["hour"]: r["n"] for r in store.rows("SELECT hour, COUNT(*) n FROM downloads WHERE ok=1 GROUP BY hour")}
    return jsonify(platform=q("platform"), fmt=q("fmt"), quality=q("quality"), hours=[hours.get(h, 0) for h in range(24)])


@app.get("/admin/api/errors")
@admin_only
def admin_errors():
    return jsonify(errors=store.rows("SELECT ts, platform, fmt, quality, err, detail, title FROM downloads WHERE ok=0 ORDER BY id DESC LIMIT 100"),
                   by_code=store.rows("SELECT err k, COUNT(*) n FROM downloads WHERE ok=0 GROUP BY err ORDER BY n DESC"))


@app.get("/admin/api/settings")
@admin_only
def admin_settings():
    return jsonify(store.settings())


@app.post("/admin/api/settings")
@admin_only
def admin_save_settings():
    return jsonify(store.save_settings(body()))


@app.get("/admin/api/messages")
@admin_only
def admin_messages():
    return jsonify(messages=store.rows("SELECT id, ts, name, email, message FROM messages ORDER BY id DESC LIMIT 200"))


@app.post("/admin/api/messages/delete")
@admin_only
def admin_msg_delete():
    store.run("DELETE FROM messages WHERE id=?", (int(body().get("id", 0)),))
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
