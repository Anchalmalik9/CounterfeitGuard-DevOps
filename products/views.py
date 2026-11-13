"""Manufacturer-facing product management + public catalogue (Units II, IV, V)."""
import csv
import io
from functools import wraps

import qrcode
import qrcode.image.svg
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import urlencode
from django.views.decorators.http import require_POST

from verification.forms import SearchForm
from verification.models import ScanLog

from .forms import GenerateUnitsForm, ProductForm, UnitStatusForm
from .models import Category, Product, ProductUnit


def manufacturer_required(view_func):
    """Allow only logged-in users who have a Manufacturer profile."""

    @wraps(view_func)
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not hasattr(request.user, "manufacturer"):
            messages.warning(request, "Please complete your manufacturer profile first.")
            return redirect("accounts:manufacturer_setup")
        return view_func(request, *args, **kwargs)

    return _wrapped


def _owned_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if product.manufacturer.user_id != request.user.id and not request.user.is_staff:
        raise PermissionDenied("You do not own this product.")
    return product


# ---------------------------------------------------------------------------
# Public catalogue
# ---------------------------------------------------------------------------
def product_list(request):
    """Public catalogue with GET-based search (Unit IV - GET)."""
    form = SearchForm(request.GET or None)
    products = Product.objects.filter(is_active=True).select_related("manufacturer", "category")
    if form.is_valid() and form.cleaned_data["q"]:
        q = form.cleaned_data["q"]
        products = products.filter(Q(name__icontains=q) | Q(sku__icontains=q) | Q(manufacturer__company_name__icontains=q))
    page = Paginator(products, 12).get_page(request.GET.get("page"))
    return render(request, "products/product_list.html", {
        "form": form, "page_obj": page, "categories": Category.objects.annotate(n=Count("products")),
        "extra_qs": urlencode({"q": request.GET.get("q", "")}),
    })


def category_products(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True).select_related("manufacturer")
    return render(request, "products/category.html", {"category": category, "products": products})


def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related("manufacturer", "category"), pk=pk)
    is_owner = request.user.is_authenticated and product.manufacturer.user_id == request.user.id
    context = {"product": product, "is_owner": is_owner}
    if is_owner or request.user.is_staff:
        units = product.units.all()
        status = request.GET.get("status")
        if status in ProductUnit.Status.values:
            units = units.filter(status=status)
        context["page_obj"] = Paginator(units, 25).get_page(request.GET.get("page"))
        context["status_choices"] = ProductUnit.Status.choices
        context["current_status"] = status
        context["extra_qs"] = urlencode({"status": status or ""})
    return render(request, "products/product_detail.html", context)


# ---------------------------------------------------------------------------
# Manufacturer dashboard & CRUD
# ---------------------------------------------------------------------------
@manufacturer_required
def dashboard(request):
    manufacturer = request.user.manufacturer
    products = manufacturer.products.annotate(
        units_total=Count("units", distinct=True),
        units_flagged=Count("units", filter=Q(units__status=ProductUnit.Status.FLAGGED), distinct=True),
    )
    scans = ScanLog.objects.filter(unit__product__manufacturer=manufacturer)
    summary = {
        "products": products.count(),
        "units": ProductUnit.objects.filter(product__manufacturer=manufacturer).count(),
        "genuine": scans.filter(result=ScanLog.Result.GENUINE).count(),
        "suspicious": scans.filter(result=ScanLog.Result.SUSPICIOUS).count(),
        "counterfeit": scans.filter(result=ScanLog.Result.COUNTERFEIT).count(),
    }
    return render(request, "products/dashboard.html", {
        "manufacturer": manufacturer,
        "products": products,
        "summary": summary,
        "recent_scans": scans.select_related("unit__product")[:10],
        "flagged_units": ProductUnit.objects.flagged().filter(product__manufacturer=manufacturer).select_related("product")[:10],
    })


@manufacturer_required
def product_create(request):
    if request.method == "POST":
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save(commit=False)
            product.manufacturer = request.user.manufacturer
            product.save()
            messages.success(request, f"Product “{product.name}” created. Now generate serialised units.")
            return redirect("products:generate_units", pk=product.pk)  # POST → redirect → GET
    else:
        form = ProductForm()
    return render(request, "products/product_form.html", {"form": form, "title": "Add product"})


@manufacturer_required
def product_update(request, pk):
    product = _owned_product(request, pk)
    form = ProductForm(request.POST or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Product updated.")
        return redirect(product)
    return render(request, "products/product_form.html", {"form": form, "title": f"Edit {product.name}", "product": product})


@manufacturer_required
def product_delete(request, pk):
    product = _owned_product(request, pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"Product “{name}” and all its units were deleted.")
        return redirect("products:dashboard")
    return render(request, "products/product_confirm_delete.html", {"product": product})


@manufacturer_required
def generate_units(request, pk):
    product = _owned_product(request, pk)
    if request.method == "POST":
        form = GenerateUnitsForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            with transaction.atomic():
                units = [
                    ProductUnit(product=product, batch_number=data["batch_number"], manufactured_on=data["manufactured_on"])
                    for _ in range(data["quantity"])
                ]
                for unit in units:  # signature is computed in save(); bulk_create skips save()
                    unit.save()
            messages.success(request, f"{len(units)} units generated for batch {data['batch_number']}.")
            return redirect("products:labels", pk=product.pk)
    else:
        form = GenerateUnitsForm()
    return render(request, "products/generate_units.html", {"form": form, "product": product})


@manufacturer_required
def labels(request, pk):
    """Printable QR labels for the latest units of a product."""
    product = _owned_product(request, pk)
    batch = request.GET.get("batch")
    units = product.units.all()
    if batch:
        units = units.filter(batch_number=batch)
    return render(request, "products/labels.html", {"product": product, "units": units[:60], "batch": batch})


@manufacturer_required
def export_units_csv(request, pk):
    product = _owned_product(request, pk)
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{product.sku}-units.csv"'
    writer = csv.writer(response)
    writer.writerow(["serial_number", "secret_code", "batch_number", "manufactured_on", "status", "verify_count", "verify_url"])
    for unit in product.units.all().iterator():
        writer.writerow([unit.serial_number, unit.secret_code, unit.batch_number, unit.manufactured_on,
                         unit.status, unit.verify_count, request.build_absolute_uri(unit.verification_path())])
    return response


# ---------------------------------------------------------------------------
# Unit-level views – serial captured with a regular-expression URL (re_path)
# ---------------------------------------------------------------------------
@manufacturer_required
def unit_detail(request, serial):
    unit = get_object_or_404(ProductUnit.objects.select_related("product__manufacturer"), serial_number=serial)
    _owned_product(request, unit.product_id)
    form = UnitStatusForm(request.POST or None, instance=unit)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Status of {unit.serial_number} changed to {unit.get_status_display()}.")
        return redirect(unit)
    return render(request, "products/unit_detail.html", {
        "unit": unit, "form": form, "scans": unit.scans.all()[:50],
        "verify_url": request.build_absolute_uri(unit.verification_path()),
    })


@manufacturer_required
def unit_qr(request, serial):
    """Returns an SVG QR code that encodes the verification URL."""
    unit = get_object_or_404(ProductUnit, serial_number=serial)
    _owned_product(request, unit.product_id)
    img = qrcode.make(request.build_absolute_uri(unit.verification_path()), image_factory=qrcode.image.svg.SvgPathFillImage, box_size=8)
    buffer = io.BytesIO()
    img.save(buffer)
    return HttpResponse(buffer.getvalue(), content_type="image/svg+xml")


@manufacturer_required
@require_POST
def recall_batch(request, pk):
    product = _owned_product(request, pk)
    batch = request.POST.get("batch_number", "").strip().upper()
    updated = product.units.filter(batch_number=batch).update(status=ProductUnit.Status.RECALLED)
    if updated:
        messages.warning(request, f"{updated} units in batch {batch} marked as recalled.")
    else:
        messages.error(request, f"No units found for batch “{batch}”.")
    return redirect(product)
