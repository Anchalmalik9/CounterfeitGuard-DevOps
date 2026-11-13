from django.contrib import admin, messages

from .models import Category, Manufacturer, Product, ProductUnit


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    list_display = ("company_name", "registration_number", "country", "user", "is_verified", "created_at")
    list_filter = ("is_verified", "country")
    search_fields = ("company_name", "registration_number", "user__username")
    list_editable = ("is_verified",)
    actions = ["approve"]

    @admin.action(description="Approve selected manufacturers")
    def approve(self, request, queryset):
        updated = queryset.update(is_verified=True)
        self.message_user(request, f"{updated} manufacturer(s) approved.", messages.SUCCESS)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


class ProductUnitInline(admin.TabularInline):
    model = ProductUnit
    extra = 0
    fields = ("serial_number", "batch_number", "status", "verify_count", "last_verified_at")
    readonly_fields = ("serial_number", "verify_count", "last_verified_at")
    show_change_link = True
    max_num = 0  # units are created from the manufacturer dashboard


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "manufacturer", "category", "mrp", "is_active", "unit_count", "flagged_count")
    list_filter = ("is_active", "category", "manufacturer")
    search_fields = ("name", "sku", "manufacturer__company_name")
    inlines = [ProductUnitInline]


@admin.register(ProductUnit)
class ProductUnitAdmin(admin.ModelAdmin):
    list_display = ("serial_number", "product", "batch_number", "status", "verify_count", "first_verified_at")
    list_filter = ("status", "product__manufacturer", "batch_number")
    search_fields = ("serial_number", "batch_number", "product__name")
    readonly_fields = ("serial_number", "secret_code", "signature", "verify_count", "first_verified_at", "last_verified_at")
    actions = ["mark_flagged", "mark_recalled", "mark_active"]

    @admin.action(description="Flag as possible clone")
    def mark_flagged(self, request, queryset):
        queryset.update(status=ProductUnit.Status.FLAGGED)

    @admin.action(description="Mark as recalled")
    def mark_recalled(self, request, queryset):
        queryset.update(status=ProductUnit.Status.RECALLED)

    @admin.action(description="Reset to active")
    def mark_active(self, request, queryset):
        queryset.update(status=ProductUnit.Status.ACTIVE)
