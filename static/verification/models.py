"""Verification and counterfeit-reporting models."""
from django.conf import settings
from django.db import models
from django.urls import reverse

from products.models import ProductUnit


class ScanLog(models.Model):
    """Every verification attempt is logged — the history is what lets us
    detect cloned serials (same serial verified from many places)."""

    class Result(models.TextChoices):
        GENUINE = "genuine", "Genuine"
        SUSPICIOUS = "suspicious", "Suspicious"
        COUNTERFEIT = "counterfeit", "Counterfeit"

    unit = models.ForeignKey(ProductUnit, on_delete=models.SET_NULL, null=True, blank=True, related_name="scans")
    serial_entered = models.CharField(max_length=40)
    result = models.CharField(max_length=12, choices=Result.choices)
    risk_score = models.PositiveSmallIntegerField(default=0)
    reason = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True)
    location = models.CharField(max_length=120, blank=True, help_text="City reported by the user")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="scans")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("view_analytics", "Can view verification analytics")]

    def __str__(self):
        return f"{self.serial_entered} → {self.get_result_display()}"

    def get_absolute_url(self):
        return reverse("verification:result", kwargs={"scan_id": self.pk})


class CounterfeitReport(models.Model):
    """A report filed by a consumer who believes they bought a fake."""

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        INVESTIGATING = "investigating", "Under investigation"
        CONFIRMED = "confirmed", "Confirmed counterfeit"
        DISMISSED = "dismissed", "Dismissed"

    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name="reports")
    scan = models.ForeignKey(ScanLog, on_delete=models.SET_NULL, null=True, blank=True, related_name="reports")
    serial_number = models.CharField(max_length=40, blank=True)
    product_name = models.CharField(max_length=150)
    seller_name = models.CharField(max_length=150)
    purchase_location = models.CharField(max_length=200)
    purchase_date = models.DateField()
    price_paid = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.OPEN)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_reports"
    )
    inspector_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("investigate_report", "Can investigate counterfeit reports")]

    def __str__(self):
        return f"Report #{self.pk} – {self.product_name}"

    def get_absolute_url(self):
        return reverse("verification:report_detail", kwargs={"pk": self.pk})
