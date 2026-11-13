"""Context available to every template."""
from django.conf import settings


def site_context(request):
    user = request.user
    return {
        "SITE_NAME": "CounterfeitGuard",
        # Theme preference is stored in a plain cookie (Unit VI - Cookies)
        "theme": request.COOKIES.get("cg_theme", "light"),
        "is_manufacturer": user.is_authenticated and hasattr(user, "manufacturer"),
        "is_inspector": user.is_authenticated
        and (user.is_superuser or user.groups.filter(name="Inspectors").exists()),
        "DEBUG": settings.DEBUG,
    }
