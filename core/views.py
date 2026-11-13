"""Public pages, cookie demo, health check and custom error handlers."""
from django.db import connection
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_POST

from products.models import Manufacturer, Product, ProductUnit
from verification.models import CounterfeitReport, ScanLog


def home(request):
    context = {
        "stats": {
            "manufacturers": Manufacturer.objects.filter(is_verified=True).count(),
            "products": Product.objects.filter(is_active=True).count(),
            "units": ProductUnit.objects.count(),
            "scans": ScanLog.objects.count(),
            "fakes_caught": ScanLog.objects.filter(result=ScanLog.Result.COUNTERFEIT).count(),
            "reports": CounterfeitReport.objects.count(),
        },
        "recent_scans": ScanLog.objects.select_related("unit__product")[:5],
    }
    return render(request, "core/home.html", context)


def about(request):
    return render(request, "core/about.html")


def how_it_works(request):
    steps = [
        ("Register", "Manufacturers register their brand and products on CounterfeitGuard."),
        ("Serialise", "Every physical unit gets a unique serial + secret scratch code signed with HMAC-SHA256."),
        ("Label", "A QR label and scratch panel are printed on each package."),
        ("Verify", "Buyers scan the QR or type serial + code to check authenticity instantly."),
        ("Detect", "Repeated or impossible scans flag cloned labels automatically."),
        ("Act", "Consumers report fakes; inspectors investigate and confirm."),
    ]
    return render(request, "core/how_it_works.html", {"steps": steps})


@require_POST
def set_theme(request):
    """Stores the UI theme in a cookie for one year (Unit VI - Cookies)."""
    theme = request.POST.get("theme", "light")
    if theme not in ("light", "dark"):
        theme = "light"
    next_url = request.POST.get("next") or "/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/"
    response = redirect(next_url)
    response.set_cookie("cg_theme", theme, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return response


@require_GET
def health(request):
    """Lightweight endpoint for the load balancer health check."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        db_ok = True
    except Exception:  # pragma: no cover - only hit when DB is down
        db_ok = False
    return JsonResponse({"status": "ok" if db_ok else "degraded", "database": db_ok}, status=200 if db_ok else 503)


def robots_txt(request):
    return HttpResponse("User-agent: *\nDisallow: /admin/\n", content_type="text/plain")


# ---------------------------------------------------------------------------
# Custom error handlers (Unit II). Active when DEBUG=False.
# ---------------------------------------------------------------------------
def bad_request(request, exception=None):
    return render(request, "errors/400.html", status=400)


def permission_denied(request, exception=None):
    return render(request, "errors/403.html", status=403)


def page_not_found(request, exception=None):
    return render(request, "errors/404.html", {"path": request.path}, status=404)


def server_error(request):
    return render(request, "errors/500.html", status=500)
