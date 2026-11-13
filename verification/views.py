"""Consumer verification flow, counterfeit reports and inspector workflow."""
import json

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import urlencode
from django.views.decorators.http import require_GET

from products.models import ProductUnit

from . import services
from .forms import CounterfeitReportForm, ReportReviewForm, VerifyForm
from .models import CounterfeitReport, ScanLog

CG = settings.COUNTERFEIT_GUARD


def _remember_serial(response, request, serial):
    """Keep the last N verified serials in a cookie (Unit VI - Cookies)."""
    try:
        recent = json.loads(request.COOKIES.get(CG["RECENT_COOKIE_NAME"], "[]"))
        if not isinstance(recent, list):
            recent = []
    except json.JSONDecodeError:
        recent = []
    recent = [s for s in recent if s != serial]
    recent.insert(0, serial)
    response.set_cookie(CG["RECENT_COOKIE_NAME"], json.dumps(recent[: CG["RECENT_COOKIE_MAX"]]),
                        max_age=60 * 60 * 24 * 30, httponly=True, samesite="Lax")
    return response


def _run_verification(request, form):
    data = form.cleaned_data
    outcome = services.verify_and_log(request, data["serial_number"], data["secret_code"], data.get("location", ""))

    # Session: which scans this browser may view + a simple counter (Unit VI - Sessions)
    allowed = request.session.get("scan_ids", [])
    allowed.append(outcome.scan.pk)
    request.session["scan_ids"] = allowed[-50:]
    request.session["verification_count"] = request.session.get("verification_count", 0) + 1

    # POST → Redirect → GET, so refreshing the result page never re-submits (Unit IV)
    response = redirect("verification:result", scan_id=outcome.scan.pk)
    return _remember_serial(response, request, data["serial_number"])


def verify(request):
    """GET shows the form (optionally pre-filled from query params); POST verifies."""
    if request.method == "POST":
        form = VerifyForm(request.POST)
        if form.is_valid():
            return _run_verification(request, form)
    else:
        form = VerifyForm(initial={"serial_number": request.GET.get("serial", "")})
    return render(request, "verification/verify.html", {"form": form})


def verify_qr(request, serial):
    """Landing page for a scanned QR label. The serial is captured by a regex URL
    and the code comes from the query string; the user confirms with a POST."""
    form = VerifyForm(initial={"serial_number": serial, "secret_code": request.GET.get("code", "")})
    return render(request, "verification/verify.html", {"form": form, "from_qr": True})


def result(request, scan_id):
    scan = get_object_or_404(ScanLog.objects.select_related("unit__product__manufacturer"), pk=scan_id)
    can_view = (
        scan_id in request.session.get("scan_ids", [])
        or (request.user.is_authenticated and (scan.user_id == request.user.id or request.user.is_staff))
    )
    if not can_view:
        raise PermissionDenied("You can only view your own verification results.")
    return render(request, "verification/result.html", {"scan": scan, "unit": scan.unit})


def history(request):
    try:
        recent_serials = json.loads(request.COOKIES.get(CG["RECENT_COOKIE_NAME"], "[]"))
    except json.JSONDecodeError:
        recent_serials = []
    session_scans = ScanLog.objects.filter(pk__in=request.session.get("scan_ids", [])).select_related("unit__product")
    return render(request, "verification/history.html", {
        "recent_serials": recent_serials,
        "session_scans": session_scans,
        "verification_count": request.session.get("verification_count", 0),
    })


def clear_history(request):
    if request.method == "POST":
        response = redirect("verification:history")
        response.delete_cookie(CG["RECENT_COOKIE_NAME"])
        request.session.pop("scan_ids", None)
        request.session["verification_count"] = 0
        messages.info(request, "Your verification history was cleared.")
        return response
    return redirect("verification:history")


@require_GET
def api_status(request, serial):
    """Public read-only JSON endpoint – reveals only whether a serial exists."""
    unit = ProductUnit.objects.select_related("product__manufacturer").filter(serial_number=serial).first()
    if unit is None:
        return JsonResponse({"serial": serial, "registered": False}, status=404)
    return JsonResponse({
        "serial": serial,
        "registered": True,
        "product": unit.product.name,
        "manufacturer": unit.product.manufacturer.company_name,
        "status": unit.status,
        "times_verified": unit.verify_count,
    })


# ---------------------------------------------------------------------------
# Counterfeit reports
# ---------------------------------------------------------------------------
@login_required
def report_create(request):
    scan = None
    scan_id = request.GET.get("scan")
    if scan_id and scan_id.isdigit() and int(scan_id) in request.session.get("scan_ids", []):
        scan = ScanLog.objects.select_related("unit__product").filter(pk=scan_id).first()

    if request.method == "POST":
        form = CounterfeitReportForm(request.POST)
        if form.is_valid():
            report = form.save(commit=False)
            report.reporter = request.user
            report.scan = scan
            report.save()
            messages.success(request, f"Thank you! Report #{report.pk} has been submitted to our inspectors.")
            return redirect(report)  # PRG pattern
    else:
        initial = {"purchase_date": timezone.localdate()}
        if scan:
            initial["serial_number"] = scan.serial_entered
            if scan.unit:
                initial["product_name"] = scan.unit.product.name
        form = CounterfeitReportForm(initial=initial)
    return render(request, "verification/report_form.html", {"form": form, "scan": scan})


@login_required
def report_list(request):
    reports = CounterfeitReport.objects.filter(reporter=request.user)
    return render(request, "verification/report_list.html", {"reports": reports})


@login_required
def report_detail(request, pk):
    report = get_object_or_404(CounterfeitReport.objects.select_related("reporter", "assigned_to"), pk=pk)
    is_inspector = request.user.has_perm("verification.investigate_report")
    if report.reporter_id != request.user.id and not is_inspector:
        raise PermissionDenied
    form = None
    if is_inspector:
        form = ReportReviewForm(request.POST or None, instance=report)
        if request.method == "POST" and form.is_valid():
            report = form.save(commit=False)
            report.assigned_to = request.user
            report.save()
            messages.success(request, f"Report #{report.pk} updated to “{report.get_status_display()}”.")
            return redirect(report)
    return render(request, "verification/report_detail.html", {"report": report, "form": form})


@permission_required("verification.investigate_report", raise_exception=True)
def inspector_dashboard(request):
    status = request.GET.get("status", "open")
    reports = CounterfeitReport.objects.select_related("reporter")
    if status in CounterfeitReport.Status.values:
        reports = reports.filter(status=status)
    last_30 = timezone.now() - timezone.timedelta(days=30)
    daily = (ScanLog.objects.filter(created_at__gte=last_30)
             .annotate(day=TruncDate("created_at")).values("day", "result")
             .annotate(n=Count("id")).order_by("day"))
    return render(request, "verification/inspector_dashboard.html", {
        "page_obj": Paginator(reports, 20).get_page(request.GET.get("page")),
        "status": status,
        "extra_qs": urlencode({"status": status}),
        "status_choices": CounterfeitReport.Status.choices,
        "by_result": ScanLog.objects.values("result").annotate(n=Count("id")).order_by("result"),
        "daily": daily,
        "hot_units": ProductUnit.objects.filter(status=ProductUnit.Status.FLAGGED).select_related("product")[:10],
        "counterfeit_serials": (ScanLog.objects.filter(result=ScanLog.Result.COUNTERFEIT)
                                .values("serial_entered").annotate(n=Count("id")).order_by("-n")[:10]),
    })
