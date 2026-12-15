BROOKLOAD
=========
START
 1) Extract the WHOLE zip (right-click > Extract All). Never run it from inside the zip.
 2) Double-click run.bat and keep the black window open. The site opens at http://127.0.0.1:5000
 3) Never double-click static/index.html (it only works through run.bat).

ADMIN PANEL  ->  http://127.0.0.1:5000/admin
 - Open config.py, set  ADMIN_PASSWORD = "a-long-secret-password"  and restart run.bat.
 - Panel: overview + charts, ads, site settings, platforms on/off (X is ready, off by default),
   errors log, anonymous activity, contact messages. Ads/settings saved there override config.py.
 - No IP addresses or personal data are stored. Visitors are counted with a daily anonymous hash.
 - Data is stored in the data/ folder (brook.db). Back it up if you move the site.

QUALITY
 - After pasting a link the site lists ONLY the qualities the source really offers (up to 8K when available),
   with the real resolution and an estimated size. "Original / Best available" takes the highest.
 - Nothing is upscaled. 4K/8K files often use VP9/AV1 video: if a player can't open one, use VLC.
 - PREFER_COMPAT in config.py: when several encodings of the same resolution exist, prefer H.264 (plays everywhere).

INSTAGRAM / FACEBOOK (login needed for most videos)
 - Install the browser extension "Get cookies.txt LOCALLY", log in to Instagram (use a spare account),
   export cookies, save as cookies.txt next to app.py, restart run.bat. Cookies are used only for Instagram/Facebook.

SHARE WITHOUT FILES: keep run.bat open, double-click share.bat, send the https://xxxx.trycloudflare.com link.
 Works only while both windows are open. The link changes each time.

ADS: paste ad-network code in the admin panel (Ads) or in config.py (AD_*_HTML).
 160x600 on both sides (desktop), 728x90 in the middle and at the bottom (small on mobile).

PAGES: /page/about, /page/privacy, /page/terms (generic templates: review them for your country),
 /robots.txt and /sitemap.xml are generated automatically.

بالدارجة: فك الضغط كامل، ضغط جوج مرات على run.bat وخلي النافذة السودة محلولة. اللوحة: /admin بعد ما تحط ADMIN_PASSWORD فـ config.py.

DOWNLOAD POPUP: a window appears while downloading (progress, speed, ETA) with Pause / Resume / Cancel / Minimize.
 Pause keeps the partial file on the server for 1 hour so Resume continues from the same place (not possible during the final 'processing' step).
PINTEREST: has its own button. Paste a pin link (pinterest.* or pin.it/...). Only video pins are downloadable; the quality list appears when the pin offers several.
