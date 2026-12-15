import os
# ====== BROOKLOAD settings (edit these) ======
SITE_NAME = "BROOKLOAD"
TIKTOK_1_URL = "https://www.tiktok.com/@brook_vx1"   # first channel
TIKTOK_2_URL = "https://www.tiktok.com/@brook.vx1"   # second channel
INSTAGRAM_URL = "https://www.instagram.com/reda_c15/"
CONTACT_EMAIL = ""            # shown in the Contact section (optional)

# ---- Admin dashboard: open http://127.0.0.1:5000/admin ----
# Put a STRONG password here. While it is empty the admin panel is disabled.
ADMIN_PASSWORD = os.environ.get("BROOK_ADMIN_PASSWORD", "")   # e.g. ADMIN_PASSWORD = "my-long-secret-password"

# ---- Limits / protection ----
MAX_MINUTES = 120             # refuse videos longer than this
MAX_FILE_MB = 2048            # refuse files bigger than this
RATE_LIMIT = 10               # max downloads per IP ...
RATE_WINDOW_SECONDS = 600     # ... per this many seconds
MAX_CONCURRENT_JOBS = 3       # downloads running at the same time on the server

# ---- Supported platforms (admin panel can switch them on/off) ----
PLATFORMS = {
    "youtube":   {"hosts": ["youtube.com", "youtu.be"], "enabled": True,  "login": False},
    "tiktok":    {"hosts": ["tiktok.com"],              "enabled": True,  "login": False},
    "instagram": {"hosts": ["instagram.com"],           "enabled": True,  "login": True},
    "facebook":  {"hosts": ["facebook.com", "fb.watch", "fb.com"], "enabled": True, "login": True},
    "pinterest": {"hosts": ["pinterest.com", "pin.it"], "pattern": r"(^|\.)pinterest\.(com|co\.[a-z]{2}|com\.[a-z]{2}|[a-z]{2})$", "enabled": True, "login": False},
    "x":         {"hosts": ["x.com", "twitter.com"],    "enabled": False, "login": False},  # prepared, off by default
}

# ---- Ads (also editable from the admin panel) ----
ADS_ENABLED = True
AD_LEFT_HTML = ""      # 160x600
AD_RIGHT_HTML = ""     # 160x600
AD_MIDDLE_HTML = ""    # 728x90
AD_BOTTOM_HTML = ""    # 728x90

# ---- Instagram / login-required videos ----
# Export your cookies to cookies.txt next to app.py (see README), or: COOKIES_BROWSER = "firefox"
COOKIES_FILE = "cookies.txt"
COOKIES_BROWSER = ""

# True = when several qualities exist, prefer H.264 (plays everywhere) at <=1080p.
PREFER_COMPAT = True
