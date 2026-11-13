from django.urls import path, re_path

from products.models import SERIAL_REGEX

from . import views

app_name = "verification"

urlpatterns = [
    path("", views.verify, name="verify"),
    path("result/<int:scan_id>/", views.result, name="result"),
    path("history/", views.history, name="history"),
    path("history/clear/", views.clear_history, name="clear_history"),
    # QR labels point here: /verify/q/CG-1A2B3C4D5E/?code=XXXXXXXX
    re_path(rf"^q/(?P<serial>{SERIAL_REGEX})/$", views.verify_qr, name="verify_qr"),
    re_path(rf"^api/status/(?P<serial>{SERIAL_REGEX})/$", views.api_status, name="api_status"),
    path("reports/", views.report_list, name="report_list"),
    path("reports/new/", views.report_create, name="report_create"),
    path("reports/<int:pk>/", views.report_detail, name="report_detail"),
    path("inspector/", views.inspector_dashboard, name="inspector_dashboard"),
]
