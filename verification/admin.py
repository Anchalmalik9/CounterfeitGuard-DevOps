from django.contrib import admin

from .models import CounterfeitReport, ScanLog


@admin.register(ScanLog)
class ScanLogAdmin(admin.ModelAdmin):
    list_display = ("serial_entered", "result", "risk_score", "ip_address", "location", "user", "created_at")
    list_filter = ("result", "created_at")
    search_fields = ("serial_entered", "ip_address", "location")
    date_hierarchy = "created_at"
    readonly_fields = [f.name for f in ScanLog._meta.fields]

    def has_add_permission(self, request):
        return False  # logs are created only by the verification engine


@admin.register(CounterfeitReport)
class CounterfeitReportAdmin(admin.ModelAdmin):
    list_display = ("id", "product_name", "seller_name", "purchase_location", "status", "reporter", "assigned_to", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("product_name", "seller_name", "serial_number", "purchase_location")
    list_editable = ("status",)
    raw_id_fields = ("scan",)
    fieldsets = (
        ("Product", {"fields": ("serial_number", "product_name", "scan")}),
        ("Purchase", {"fields": ("seller_name", "purchase_location", "purchase_date", "price_paid")}),
        ("Complaint", {"fields": ("reporter", "description")}),
        ("Investigation", {"fields": ("status", "assigned_to", "inspector_notes")}),
    )
