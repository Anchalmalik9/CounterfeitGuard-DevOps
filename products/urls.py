from django.urls import path, re_path

from . import views
from .models import SERIAL_REGEX

app_name = "products"

urlpatterns = [
    path("", views.product_list, name="list"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("new/", views.product_create, name="create"),
    # Path converters: <int:pk> and <slug:slug>
    path("<int:pk>/", views.product_detail, name="detail"),
    path("<int:pk>/edit/", views.product_update, name="update"),
    path("<int:pk>/delete/", views.product_delete, name="delete"),
    path("<int:pk>/generate/", views.generate_units, name="generate_units"),
    path("<int:pk>/labels/", views.labels, name="labels"),
    path("<int:pk>/export.csv", views.export_units_csv, name="export_csv"),
    path("<int:pk>/recall/", views.recall_batch, name="recall_batch"),
    path("category/<slug:slug>/", views.category_products, name="category"),
    # Regular expressions in URLs: only well-formed serials (CG- + 10 hex) match
    re_path(rf"^unit/(?P<serial>{SERIAL_REGEX})/$", views.unit_detail, name="unit_detail"),
    re_path(rf"^unit/(?P<serial>{SERIAL_REGEX})/qr\.svg$", views.unit_qr, name="unit_qr"),
]
