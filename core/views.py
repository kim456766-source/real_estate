import logging

from django.shortcuts import render

from .security import client_ip

logger = logging.getLogger("theo.security")


def csrf_failure(request, reason=""):
    """Friendly page when a form's security token is missing/expired (instead of Django's technical page)."""
    logger.warning("CSRF failure from %s on %s: %s", client_ip(request), request.path, reason)
    return render(request, "403_csrf.html", status=403)


def healthz(request):
    """Tiny page for uptime monitors (e.g. UptimeRobot every 5 minutes). Being visited regularly keeps the
    free Render server awake, so real visitors never wait ~30 s for it to start. It also keeps the database
    connection warm. Shows nothing private."""
    from django.db import connection
    from django.http import HttpResponse
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception:
        logging.getLogger("theo.health").exception("Health check: database not reachable")
        return HttpResponse("database unavailable", status=503, content_type="text/plain")
    response = HttpResponse("ok", content_type="text/plain")
    response["Cache-Control"] = "no-store"
    return response


# ---------- Installable app (Progressive Web App) ----------
def web_manifest(request):
    """Tells phones how to install the website as an app (name, icons, colours, start page)."""
    from django.http import JsonResponse
    from django.templatetags.static import static

    from .models import SiteSetting
    site = SiteSetting.load()
    data = {
        "name": site.site_name, "short_name": site.site_name.replace(" ", "")[:12],
        "description": site.tagline,
        "start_url": "/?source=app", "scope": "/", "display": "standalone", "orientation": "portrait",
        "background_color": "#ffffff", "theme_color": "#146c43", "lang": "en",
        "categories": ["business", "lifestyle"],
        "icons": [
            {"src": static("img/app-icon-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": static("img/app-icon-512.png"), "sizes": "512x512", "type": "image/png"},
            {"src": static("img/app-icon-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "Hot deals", "url": "/properties/hot-deals/"},
            {"name": "My conversations", "url": "/inquiries/conversations/"},
        ],
    }
    response = JsonResponse(data)
    response["Content-Type"] = "application/manifest+json"
    return response


def service_worker(request):
    """Lets the installed app open fast and show a friendly page when there is no internet.
    Pages always come fresh from the server when online (never stale listings or private pages)."""
    from django.http import HttpResponse
    from django.templatetags.static import static

    from .context_processors import static_version
    precache = [static("css/style.css"), static("js/main.js"), static("img/logo.png"), static("img/app-icon-192.png")]
    js = """
const CACHE = "theo-v%(version)s";
const OFFLINE = "/offline/";
const PRECACHE = [OFFLINE, %(precache)s];
self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  if (req.mode === "navigate") {  // pages: always fresh; offline page only when there is no connection
    e.respondWith(fetch(req).catch(() => caches.match(OFFLINE)));
    return;
  }
  if (url.pathname.startsWith("/static/")) {  // design files: from the cache, fast
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
      return res;
    })));
  }
});
""" % {"version": static_version(), "precache": ", ".join(f'"{u}"' for u in precache)}
    response = HttpResponse(js, content_type="application/javascript")
    response["Cache-Control"] = "no-cache"
    response["Service-Worker-Allowed"] = "/"
    return response


def offline(request):
    return render(request, "offline.html")


def assetlinks(request):
    """Proves to Android that the Theo Property app belongs to this website (full-screen, no browser bar)."""
    from django.conf import settings
    from django.http import JsonResponse
    fingerprints = [f.strip() for f in settings.ANDROID_APP_SHA256.split(",") if f.strip()]
    data = [{"relation": ["delegate_permission/common.handle_all_urls"],
             "target": {"namespace": "android_app", "package_name": settings.ANDROID_APP_PACKAGE,
                        "sha256_cert_fingerprints": fingerprints}}] if fingerprints else []
    return JsonResponse(data, safe=False)


def get_app(request):
    """'Get the app': download the Android app (APK), with simple steps; iPhone / computer alternatives."""
    from django.conf import settings
    from django.contrib.staticfiles import finders
    from django.templatetags.static import static
    apk = settings.ANDROID_APK_FILE
    available = bool(finders.find(apk))
    return render(request, "pages/get_app.html", {"apk_url": static(apk) if available else ""})
