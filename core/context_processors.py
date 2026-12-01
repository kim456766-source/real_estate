from django.conf import settings
from django.utils.functional import SimpleLazyObject

from favorites.session import favorite_ids
from inquiries.views import my_inquiries, unread_count

from .models import SiteSetting

_STATIC_FILES = [settings.BASE_DIR / "static" / "css" / "style.css", settings.BASE_DIR / "static" / "js" / "main.js"]


def static_version():
    """Changes whenever our CSS/JS changes, so browsers never use an outdated cached copy."""
    try:
        return str(int(max(f.stat().st_mtime for f in _STATIC_FILES)))
    except OSError:
        return "1"


def _owner_updates(request):
    from properties.views import owner_updates
    return owner_updates(request)


def _report_answers(request):
    from dashboard.insights import report_answers
    return report_answers(request)


def site_context(request):
    ctx = {
        "site": SiteSetting.load(),
        "GOOGLE_MAPS_API_KEY": settings.GOOGLE_MAPS_API_KEY,
        "unread_notifications": 0,
        "fav_ids": favorite_ids(request),
        "STATIC_VERSION": static_version(),
        "google_login_enabled": settings.GOOGLE_LOGIN_ENABLED,
        # Badge on the floating "Agent replies" button (only queried when a public page shows it)
        "agent_unread": SimpleLazyObject(lambda: unread_count(request)) if hasattr(request, "session") else 0,
        # "Agent replies" chat box on pages other than a property: this device's conversations
        "chat_conversations": SimpleLazyObject(lambda: list(my_inquiries(request)[:6])) if hasattr(request, "session") else [],
        # Owners: news about the property they submitted from this device (accepted, live, not accepted)
        "owner_updates": SimpleLazyObject(lambda: _owner_updates(request)) if hasattr(request, "session") else [],
        # Answers from our team to problems reported from this device (shown at the bottom of the page)
        "report_answers": SimpleLazyObject(lambda: _report_answers(request)) if hasattr(request, "session") else [],
    }
    if request.user.is_authenticated:
        ctx["unread_notifications"] = request.user.notifications.filter(is_read=False).count()
        if request.user.is_agent and request.path.startswith("/dashboard/"):
            ctx["property_offers_count"] = request.user.property_offers.filter(agent__isnull=True).count()
        if request.user.is_admin_role and request.path.startswith("/dashboard/"):
            from dashboard.models import ProblemReport
            ctx["open_problem_reports"] = ProblemReport.objects.filter(status=ProblemReport.Status.OPEN).count()
        if request.user.is_superuser:
            from accounts.models import AgentProfile
            ctx["pending_agent_applications"] = AgentProfile.objects.filter(
                application_status=AgentProfile.Application.PENDING).count()
    return ctx
