"""Root URL configuration for CounterfeitGuard (Unit II - URLs)."""
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "CounterfeitGuard Administration"
admin.site.site_title = "CounterfeitGuard Admin"
admin.site.index_title = "Anti-Counterfeit Control Panel"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("accounts/", include("accounts.urls")),
    path("products/", include("products.urls")),
    path("verify/", include("verification.urls")),
]

# Custom error handlers (Unit II - Error Handling)
handler400 = "core.views.bad_request"
handler403 = "core.views.permission_denied"
handler404 = "core.views.page_not_found"
handler500 = "core.views.server_error"
