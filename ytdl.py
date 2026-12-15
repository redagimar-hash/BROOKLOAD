"""yt-dlp helpers: platform detection, options, quality analysis, friendly errors."""
import os, re, subprocess, time, traceback
from urllib.parse import urlparse

import imageio_ffmpeg
import yt_dlp

import config
import store

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TEST_MODE = bool(os.environ.get("BROOK_TEST"))
_cache = {}  # url -> (time, analysed info)


def platform_of(url):
    try:
        p = urlparse(url)
    except Exception:
        return None
    host = (p.hostname or "").lower()
    if p.scheme not in ("http", "https") or not host:
        return None
    if TEST_MODE and host in ("127.0.0.1", "localhost"):
        return "test"
    for name, pl in config.PLATFORMS.items():
        if any(host == h or host.endswith("." + h) for h in pl["hosts"]):
            return name
        if pl.get("pattern") and re.search(pl["pattern"], host):
            return name
    return None


def normalize(url):
    """Resolve Pinterest short links (pin.it/xxxx) to the real pin URL. Other URLs are returned unchanged."""
    try:
        host = (urlparse(url).hostname or "").lower()
        if host == "pin.it":
            import urllib.request
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as r:
                final = r.geturl()
            if platform_of(final) == "pinterest":
                return final
    except Exception:
        pass
    return url


def platform_enabled(name):
    return name == "test" or bool(store.settings()["platforms"].get(name))


def base_opts(url=""):
    o = {"quiet": True, "no_warnings": True, "noplaylist": True,
         "ffmpeg_location": FFMPEG, "socket_timeout": 20, "retries": 3}
    pl = config.PLATFORMS.get(platform_of(url) or "", {})
    if pl.get("login"):  # cookies only for platforms that need a login
        cf = os.path.join(os.path.dirname(os.path.abspath(__file__)), config.COOKIES_FILE)
        if config.COOKIES_FILE and os.path.exists(cf):
            o["cookiefile"] = cf
        elif config.COOKIES_BROWSER:
            o["cookiesfrombrowser"] = (config.COOKIES_BROWSER,)
    return o


def explain(err):
    """Return an error code (translated in the browser). Full error is printed in the console."""
    print("\n--- yt-dlp error ---\n" + "".join(traceback.format_exception_only(type(err), err)))
    t = str(err).lower()
    if any(k in t for k in ("login", "log in", "cookies", "rate-limit", "private", "sign in", "authenticat", "confirm you")):
        return "login"
    if any(k in t for k in ("unavailable", "not available", "removed", "deleted", "does not exist")):
        return "unavailable"
    return "unreadable"


# ---------------- quality analysis ----------------
_STD = [(4000, 4320, "4320p 8K"), (2000, 2160, "2160p 4K"), (1300, 1440, "1440p 2K"), (1000, 1080, "1080p Full HD"),
        (700, 720, "720p HD"), (460, 480, "480p"), (340, 360, "360p"), (230, 240, "240p")]


def _bucket(short):
    for lo, val, label in _STD:
        if short >= lo:
            return val, label
    return short, f"{short}p"


def analyse(info):
    dur = info.get("duration") or 0
    fm = info.get("formats") or []

    def size_of(f):
        s = f.get("filesize") or f.get("filesize_approx")
        if s:
            return int(s), False
        tbr = f.get("tbr") or ((f.get("vbr") or 0) + (f.get("abr") or 0))
        return (int(tbr * 125 * dur), True) if tbr and dur else (None, True)

    audios = [f for f in fm if f.get("vcodec") in (None, "none") and f.get("acodec") not in (None, "none")]
    best_a = max(audios, key=lambda f: (f.get("abr") or f.get("tbr") or 0), default=None)
    a_size = size_of(best_a)[0] if best_a else None
    groups = {}
    for f in fm:
        if f.get("vcodec") in (None, "none"):
            continue
        w, h = f.get("width"), f.get("height")
        if not (w or h):
            continue
        short = min(w, h) if (w and h) else (h or w)
        key, label = _bucket(short)
        avc = str(f.get("vcodec") or "").startswith("avc1") and key <= 1080 and config.PREFER_COMPAT
        score = (1 if avc else 0, f.get("tbr") or 0)
        if key not in groups or score > groups[key][0]:
            groups[key] = (score, f, label)
    quals = []
    for key in sorted(groups, reverse=True):
        _, f, label = groups[key]
        has_a = f.get("acodec") not in (None, "none")
        size, approx = size_of(f)
        if size and not has_a and a_size:
            size += a_size
        w, h = f.get("width"), f.get("height")
        quals.append({"key": key, "label": label, "res": f"{w}x{h}" if w and h else "", "fid": f.get("format_id"),
                      "has_audio": has_a, "size": size, "approx": approx})
    best = dict(quals[0]) if quals else {"label": "best", "res": "", "size": None, "approx": True}
    best.pop("fid", None)
    return {"qualities": quals, "best": best, "duration": dur}


def info_for(url, use_cache=True):
    hit = _cache.get(url)
    if use_cache and hit and time.time() - hit[0] < 900:
        return hit[1]
    with yt_dlp.YoutubeDL(base_opts(url)) as ydl:
        info = ydl.extract_info(url, download=False)
    data = {"title": info.get("title"), "thumbnail": info.get("thumbnail"), "duration": info.get("duration"),
            "uploader": info.get("uploader") or info.get("channel"), **analyse(info)}
    _cache[url] = (time.time(), data)
    if len(_cache) > 300:
        for k in sorted(_cache, key=lambda x: _cache[x][0])[:100]:
            _cache.pop(k, None)
    return data


def format_for(url, quality):
    if quality in (None, "", "best"):
        return "bv*+ba/b"
    data = (_cache.get(url) or (0, None))[1]
    e = next((x for x in (data or {}).get("qualities", []) if str(x["key"]) == str(quality)), None)
    if not e or not e.get("fid"):
        return "bv*+ba/b"
    fid = e["fid"]
    return fid if e["has_audio"] else f"{fid}+ba[acodec^=mp4a]/{fid}+ba/{fid}/b"


def fix_audio(path):
    """Make sure the sound inside the MP4 is AAC (opus inside mp4 is silent in many Windows players)."""
    try:
        out = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True).stderr
        m = re.search(r"Audio: (\w+)", out)
        if m and m.group(1).lower() not in ("aac", "mp3"):
            tmp = path + ".fix.mp4"
            subprocess.run([FFMPEG, "-y", "-i", path, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                            "-movflags", "+faststart", tmp], capture_output=True)
            if os.path.exists(tmp) and os.path.getsize(tmp) > 0:
                os.replace(tmp, path)
    except Exception:
        traceback.print_exc()
