from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from accounts import google
from core.views import assetlinks, get_app, healthz, offline, service_worker, web_manifest
from dashboard.insights import report_answer_seen, report_problem

urlpatterns = [
    path("healthz/", healthz, name="healthz"),  # for uptime monitors: keeps the free server awake
    path("report/", report_problem, name="report_problem"),  # "Report a problem" (anyone)
    path("report/<int:pk>/seen/", report_answer_seen, name="report_answer_seen"),
    # Installable app (Progressive Web App)
    path("manifest.webmanifest", web_manifest, name="web_manifest"),
    path("sw.js", service_worker, name="service_worker"),
    path("offline/", offline, name="offline"),
    path("i18n/", include("django.conf.urls.i18n")),  # language menu (set_language)
    path("app/", get_app, name="get_app"),  # download the Android app (APK)
    path(".well-known/assetlinks.json", assetlinks, name="assetlinks"),  # proves the Android app is ours
    path("admin/", admin.site.urls),
    # Sign in with Google (staff only). The callback address must match the one set in Google Cloud.
    path("auth/google/", google.google_start, name="google_login"),
    path("auth/google/callback/", google.google_callback, name="google_callback"),
    path("", include("pages.urls")),
    path("accounts/", include("accounts.urls")),
    path("properties/", include("properties.urls")),
    path("inquiries/", include("inquiries.urls")),
    path("appointments/", include("appointments.urls")),
    path("favorites/", include("favorites.urls")),
    path("notifications/", include("notifications.urls")),
    path("blog/", include("blog.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("api/v1/", include("api.urls")),
    path("api-auth/", include("rest_framework.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
