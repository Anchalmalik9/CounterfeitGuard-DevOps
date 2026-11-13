# Syllabus → Code Mapping

Every topic in the course syllabus and where it is implemented in CounterfeitGuard.

## Unit I – Introduction to Django

| Topic | Where |
|---|---|
| Installing Python & Django | `requirements.txt`, README → *Local setup* |
| Setting up project in editor | README → *Local setup* (virtualenv + VS Code / PyCharm) |
| Projects vs Apps | `config/` is the **project**; `core`, `accounts`, `products`, `verification` are **apps** |
| Project structure | README → *Project structure* |
| Creating your first project | Created with `django-admin startproject config .` |
| `django-admin` & `manage.py` commands | `startproject`, `startapp`, `runserver`, `makemigrations`, `migrate`, `createsuperuser`, `shell`, `test`, `collectstatic`, plus **custom commands** `setup_roles` and `seed_demo` (`core/management/commands/`) |
| App structure / creating an app | Each app has `apps.py`, `models.py`, `views.py`, `urls.py`, `forms.py`, `admin.py`, `migrations/`, `tests/` — created with `python manage.py startapp <name>` |

## Unit II – Views and URLs

| Topic | Where |
|---|---|
| Creating views & mapping to URLs | `*/views.py` + `*/urls.py`, included from `config/urls.py` with namespaces |
| View logic | `products/views.py::dashboard` (aggregations), `verification/views.py::_run_verification` |
| HTTP requests | `request.method`, `request.GET`, `request.POST`, `request.META` (IP, user-agent) in `verification/services.py::client_ip` |
| Requests and responses | `HttpResponse` (CSV export, robots.txt), `JsonResponse` (`/health/`, `/verify/api/status/…`), SVG response (`unit_qr`), `redirect()` |
| Understanding URLs | `config/urls.py` with `include()` and `app_name` namespaces |
| Mapping URLs with params | `<int:pk>`, `<int:scan_id>`, `<slug:slug>` in `products/urls.py`, `verification/urls.py` |
| Regular expressions in URLs | `re_path(r"^unit/(?P<serial>CG-[A-F0-9]{10})/$")` – only well-formed serials match (`products/urls.py`, `verification/urls.py`) |
| Error handling | `handler400/403/404/500` in `config/urls.py` → `core/views.py`; templates in `templates/errors/`; `get_object_or_404`, `PermissionDenied` |

## Unit III – Templates, Debugging and Testing

| Topic | Where |
|---|---|
| Templates intro / creating templates | `templates/` (project-level, set in `TEMPLATES['DIRS']`) |
| Django Template Language | All templates: `{{ var }}`, filters (`date`, `timesince`, `truncatewords`, `pluralize`, `default`, `linebreaksbr`, `urlencode`) |
| Template tags | `{% url %}`, `{% csrf_token %}`, `{% include %}`, `{% with %}`, `{% now %}`, `{% static %}` |
| Custom template tags/filters | `core/templatetags/cg_tags.py`: filters `badge_class`, `risk_level`, `mask`, `result_icon`; `simple_tag` `active`; `inclusion_tag` `stat_card` |
| Variables, for loops, if/else | e.g. `templates/products/dashboard.html` (`{% for %}…{% empty %}`, `{% if %}…{% else %}`) |
| Dynamic templates | Context processor `core/context_processors.py` (theme, roles) on every page; verdict colour changes with result |
| Template inheritance | `templates/base.html` with `{% block title %}`, `{% block content %}`, `{% block scripts %}`; every page `{% extends "base.html" %}`; partials in `templates/partials/` |
| Debugging | `DEBUG` from env, `LOGGING` config in `settings.py`, `logger` calls in `verification/services.py`, `core/middleware.py::RequestTimingMiddleware` (logs + `X-Response-Time-ms` header) |
| Testing | 50 tests in `*/tests/` – models, services, views, forms, auth, CSRF, cookies, sessions, permissions, template tags. Run `python manage.py test` |

## Unit IV – Forms

| Topic | Where |
|---|---|
| Introduction to forms | `accounts/forms.py`, `products/forms.py`, `verification/forms.py` |
| GET vs POST | **GET**: catalogue search (`SearchForm`), quick-verify on home page, status filters. **POST**: verification, reports, product create/edit, login, theme |
| Building forms | `forms.Form` (`VerifyForm`, `GenerateUnitsForm`) and `forms.ModelForm` (`ProductForm`, `CounterfeitReportForm`, `ManufacturerProfileForm`); generic renderer `templates/partials/form_fields.html` |
| CSRF intro & Django support | `CsrfViewMiddleware` enabled; `{% csrf_token %}` in every POST form; test `test_csrf_is_enforced` proves a POST without token gets 403 |
| POST → redirect (PRG) | `verify` → redirect to `/verify/result/<id>/`; `report_create` → redirect to report; `product_create` → redirect to generate units |
| Data validation | `clean_<field>()` methods (serial regex, SKU, future dates, positive prices, unique email) and form-wide `clean()` (description length) |

## Unit V – Models, Migrations and Admin

| Topic | Where |
|---|---|
| Creating models | `products/models.py` (Manufacturer, Category, Product, ProductUnit), `verification/models.py` (ScanLog, CounterfeitReport) |
| Migrations | `products/migrations/`, `verification/migrations/` (`makemigrations` / `migrate`) |
| Django shell (insert/update/delete) | `docs/django_shell_examples.md` |
| ORM | Filtering, `Q` objects, `F` expressions (atomic counter), `annotate`/`Count`, `TruncDate`, `values().distinct()`, `select_related`, custom `QuerySet` (`ProductUnit.objects.flagged()`) |
| Foreign keys | Product → Manufacturer, Product → Category, ProductUnit → Product, ScanLog → ProductUnit/User, CounterfeitReport → User/ScanLog; OneToOne Manufacturer → User |
| Django Admin | `products/admin.py`, `verification/admin.py`: `list_display`, `list_filter`, `search_fields`, `list_editable`, inlines, fieldsets, `date_hierarchy`, custom actions (approve, flag, recall) |
| Groups and users | Groups **Consumers**, **Manufacturers**, **Inspectors** created by `python manage.py setup_roles` (also auto-run after every `migrate`) |
| Users and permissions | Custom permissions `investigate_report`, `view_analytics` in model `Meta`; `@permission_required` on inspector dashboard; `has_perm()` in `report_detail` |
| Database configuration | `settings.py` → SQLite locally, PostgreSQL when `DB_ENGINE=postgres` (`DB_HOST`, `DB_USER`, … from env – ready for Amazon RDS) |

## Unit VI – Cookies, Sessions, Users and Authentication

| Topic | Where |
|---|---|
| Cookies | `cg_theme` (light/dark theme, 1 year) set in `core/views.py::set_theme`; `cg_recent_serials` (last 5 serials, JSON, 30 days) in `verification/views.py::_remember_serial`; `delete_cookie` in `clear_history` |
| Sessions | `request.session["scan_ids"]` (which results this browser may view), `verification_count`, `login_count`; shown on `/verify/history/` and profile |
| Creating & managing users | Sign-up with role selection (`accounts/views.py::signup`), password change views, admin user management |
| Login & logout URLs | `/accounts/login/` (`LoginView`), `/accounts/logout/` (`LogoutView`, POST-only as in Django 5), `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL` in settings |
| Using login in views | `@login_required`, custom `@manufacturer_required` decorator, `@permission_required`, `request.user.is_authenticated` in templates |
