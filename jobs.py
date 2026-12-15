"""Background download jobs with progress, pause/resume, cancel and automatic cleanup."""
import os, re, shutil, tempfile, threading, time, uuid

import yt_dlp

import config
import store
import ytdl

JOBS = {}
_lock = threading.Lock()
Cancelled = getattr(yt_dlp.utils, "DownloadCancelled", Exception)
ACTIVE = ("starting", "downloading", "processing")


def active_count():
    return sum(1 for j in JOBS.values() if j["status"] in ACTIVE)


def public(j):
    return {k: j.get(k) for k in ("id", "status", "percent", "speed", "eta", "total", "size", "error", "filename", "title")}


def start(url, fmt, quality, platform):
    jid = uuid.uuid4().hex[:16]
    job = {"id": jid, "status": "starting", "percent": 0, "speed": None, "eta": None, "total": 0, "size": 0,
           "error": None, "filename": None, "title": "", "cancel": False, "pause": False, "files_done": 0, "file": None,
           "tmp": tempfile.mkdtemp(prefix="brook_"), "created": time.time(), "finished": None,
           "params": (url, fmt, quality, platform)}
    with _lock:
        JOBS[jid] = job
    threading.Thread(target=_run, args=(job,), daemon=True).start()
    return jid


def _run(job):
    url, fmt, quality, platform = job["params"]
    tmp, title = job["tmp"], job.get("title") or ""
    try:
        try:
            data = ytdl.info_for(url)
            title = data.get("title") or ""
            job["title"] = title
            if (data.get("duration") or 0) > store.settings()["max_minutes"] * 60:
                raise ValueError("toolong")
        except ValueError:
            raise
        except Exception:
            pass  # the download itself will report the real error

        def hook(d):
            if job["cancel"] or job["pause"]:
                raise Cancelled()
            if d["status"] == "downloading":
                tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                n = len((d.get("info_dict") or {}).get("requested_formats") or [1])
                frac = (d.get("downloaded_bytes") or 0) / tot if tot else 0
                job.update(status="downloading", percent=min(99, (job["files_done"] + frac) / n * 100),
                           speed=d.get("speed"), eta=d.get("eta"), total=tot)
            elif d["status"] == "finished":
                job["files_done"] += 1
                job["status"] = "processing"

        opts = ytdl.base_opts(url) | {"outtmpl": os.path.join(tmp, "%(title).80s.%(ext)s"), "progress_hooks": [hook],
                                      "max_filesize": config.MAX_FILE_MB * 1024 * 1024, "continuedl": True}
        if fmt == "mp3":
            kbps = str(quality) if str(quality) in ("128", "192", "320") else "320"
            opts |= {"format": "bestaudio/best", "postprocessors": [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": kbps}]}
        else:
            opts |= {"format": ytdl.format_for(url, quality), "merge_output_format": "mp4"}

        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.extract_info(url, download=True)
        if job["cancel"] or job["pause"]:
            raise Cancelled()
        files = [f for f in os.listdir(tmp) if not f.endswith((".part", ".ytdl", ".fix.mp4")) and os.path.isfile(os.path.join(tmp, f))]
        if not files:
            raise ValueError("toobig")
        path = os.path.join(tmp, max(files, key=lambda f: os.path.getsize(os.path.join(tmp, f))))
        job["status"] = "processing"
        if fmt == "mp4" and path.lower().endswith(".mp4"):
            ytdl.fix_audio(path)
        job.update(file=path, size=os.path.getsize(path), filename=re.sub(r'[\\/:*?"<>|]', "", os.path.basename(path)),
                   percent=100, status="done", finished=time.time())
        store.log_download(platform, fmt, quality, True, title=title, size=job["size"])
    except Cancelled:
        if job["pause"] and not job["cancel"]:
            job.update(status="paused", speed=None, eta=None, finished=time.time())   # keep the partial files
        else:
            job.update(status="cancelled", finished=time.time())
    except Exception as e:
        code = str(e) if str(e) in ("toolong", "toobig") else ytdl.explain(e)
        job.update(status="error", error=code, finished=time.time())
        store.log_download(platform, fmt, quality, False, err=code, detail=str(e), title=title)
    finally:
        if job["status"] not in ("done", "paused"):
            shutil.rmtree(tmp, ignore_errors=True)


def pause(jid):
    j = JOBS.get(jid)
    if j and j["status"] in ("starting", "downloading") and not j["pause"]:
        j["pause"] = True
        return True
    return False


def resume(jid):
    j = JOBS.get(jid)
    if j and j["status"] == "paused":
        if not os.path.isdir(j["tmp"]):
            os.makedirs(j["tmp"], exist_ok=True)
        j.update(pause=False, cancel=False, status="starting", files_done=0, finished=None, error=None)
        threading.Thread(target=_run, args=(j,), daemon=True).start()
        return True
    return False


def cancel(jid):
    j = JOBS.get(jid)
    if not j:
        return False
    if j["status"] == "paused":
        j.update(status="cancelled", finished=time.time())
        shutil.rmtree(j["tmp"], ignore_errors=True)
        return True
    if j["status"] in ACTIVE:
        j["cancel"] = True
        return True
    return False


def gc_loop():
    while True:
        time.sleep(60)
        now = time.time()
        for jid in list(JOBS):
            j = JOBS[jid]
            limit = 3600 if j["status"] == "paused" else 900     # a paused download is kept for 1 hour
            if j["finished"] and now - j["finished"] > limit:
                shutil.rmtree(j.get("tmp") or "", ignore_errors=True)
                JOBS.pop(jid, None)


threading.Thread(target=gc_loop, daemon=True).start()
