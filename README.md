# CounterfeitGuard — System for Detecting and Mitigating Counterfeit Products

A Django web application that gives every physical product a cryptographically signed identity so that **consumers can verify authenticity in seconds**, **brands can detect cloned labels**, and **inspectors can act on counterfeit reports**.

> Built with Django 5.2 · Python 3.11+ · SQLite (local) / PostgreSQL (production)
> Next phases: push to GitHub → deploy on AWS with Terraform inside a VPC.

---

## 1. Problem & solution

Counterfeiters copy packaging, serial numbers and even holograms. A serial printed on a box is easy to copy; a serial that can only be validated together with a hidden secret, and whose usage is monitored, is not.

| Layer | How CounterfeitGuard handles it |
|---|---|
| **Identity** | Each unit gets a random serial (`CG-1A2B3C4D5E`) and a hidden 8-character scratch code. They are bound with an **HMAC-SHA256** signature using the server's secret key. |
| **Detection** | Every check is logged. The engine (`verification/services.py`) returns **Genuine**, **Suspicious** or **Counterfeit** plus a 0–100 risk score. |
| **Clone detection** | A real label verified more times than expected, or from many different IPs, is **auto-flagged** as a likely clone. |
| **Mitigation** | Consumers file reports (seller, location, price). Inspectors investigate and confirm them. Brands recall batches and watch hot-spots on their dashboard. |

### Decision rules

| Situation | Verdict | Risk |
|---|---|---|
| Serial format invalid / serial never issued | Counterfeit | 100 |
| Serial exists but scratch code wrong (label copied) | Counterfeit | 95 |
| Unit already flagged as a clone | Suspicious | 85 |
| Batch recalled | Suspicious | 70 |
| Verified ≥ `CG_SUSPICIOUS_SCAN_THRESHOLD` times (default 3) | Suspicious | 60–90 |
| Otherwise | Genuine | 0–40 |

A unit verified from `CG_AUTO_FLAG_DISTINCT_IPS` (default 4) different IPs is switched to **Flagged** automatically.

### User roles

| Role | Can do |
|---|---|
| Anonymous visitor | Verify products, view catalogue, see own verification history |
| **Consumer** | Plus: file and track counterfeit reports |
| **Manufacturer** | Register company, add products, generate serialised units, print QR labels, export CSV, recall batches, see dashboard |
| **Inspector** | Investigate reports, see analytics, most-tried fake serials, flagged units |
| Admin | Everything through Django Admin (approve brands, manage users/groups/permissions) |

---

## 2. Local setup

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/counterfeit-guard.git
cd counterfeit-guard

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Environment variables
cp .env.example .env               # Windows: copy .env.example .env

# 5. Create the database tables (also creates the 3 user groups)
python manage.py migrate

# 6. Load demo data (users, brand, products, 45 serialised units)
python manage.py seed_demo

# 7. Run
python manage.py runserver
```

Open http://127.0.0.1:8000. `seed_demo` prints a real serial and code you can verify straight away.

**Demo logins**

| Username | Password | Role |
|---|---|---|
| `admin` | `Admin@12345` | Superuser → `/admin/` |
| `inspector` | `Inspect@12345` | Inspector |
| `brand_demo` | `Brand@12345` | Manufacturer (Stride Footwear) |
| `consumer` | `Consumer@12345` | Consumer |

> `psycopg2-binary` is only needed for PostgreSQL. If it fails to install on your machine, remove that line for local development.

### Try the full flow

1. Log in as `brand_demo` → **Brand dashboard** → open a product → **Print labels**. Hover over a grey box to see the scratch code.
2. In a private window, go to **Verify** and enter that serial and code. You'll get **Genuine**.
3. Verify the same code 3 more times. It turns **Suspicious**, and after 4 different IPs it becomes **Flagged**.
4. Enter a made-up serial like `CG-0000000000`. You'll get **Counterfeit**. Click **Report this product**.
5. Log in as `inspector` → **Inspector** → open the report → set it to *Confirmed counterfeit*.

---

## 3. Project structure

```
counterfeit-guard/
├── manage.py
├── requirements.txt
├── .env.example
├── config/                    # Django PROJECT (settings, root URLs, WSGI/ASGI)
│   ├── settings.py            # env-driven: DEBUG, SECRET_KEY, DB (SQLite/PostgreSQL), logging
│   ├── urls.py                # include() of each app + custom error handlers
│   ├── wsgi.py / asgi.py
├── core/                      # home/about pages, theme cookie, /health/, error views
│   ├── middleware.py          # request timing (debugging)
│   ├── context_processors.py  # theme + role flags for every template
│   ├── templatetags/cg_tags.py
│   └── management/commands/   # setup_roles, seed_demo
├── accounts/                  # signup (with role), login/logout, profile, manufacturer profile
├── products/                  # Manufacturer, Category, Product, ProductUnit + brand dashboard
├── verification/              # ScanLog, CounterfeitReport, detection engine (services.py), inspector
├── templates/                 # base.html + per-app templates + partials + errors
├── static/css/style.css       # light/dark theme, print styles for labels
└── docs/
    ├── SYLLABUS_MAPPING.md    # every syllabus topic → file
    └── django_shell_examples.md
```

### Data model

```
User ─1:1─ Manufacturer ─1:N─ Product ─1:N─ ProductUnit ─1:N─ ScanLog ─1:N─ CounterfeitReport
                               │                                 │                 │
                         Category (N:1)                   User (N:1)        reporter / assigned_to (User)
```

---

## 4. URL map

| URL | Name |
|---|---|
| `/` | `core:home` |
| `/about/`, `/how-it-works/` | `core:about`, `core:how_it_works` |
| `/theme/` (POST) | `core:set_theme` – cookie |
| `/health/` | `core:health` – JSON for load-balancer health checks |
| `/accounts/signup/`, `/login/`, `/logout/`, `/profile/` | `accounts:*` |
| `/accounts/manufacturer/` | `accounts:manufacturer_setup` |
| `/products/` | `products:list` (GET search) |
| `/products/dashboard/` | `products:dashboard` |
| `/products/<int:pk>/` (+ `edit/`, `delete/`, `generate/`, `labels/`, `export.csv`, `recall/`) | `products:*` |
| `/products/category/<slug:slug>/` | `products:category` |
| `^/products/unit/(?P<serial>CG-[A-F0-9]{10})/$` | `products:unit_detail` (regex) |
| `^/products/unit/(?P<serial>…)/qr.svg$` | `products:unit_qr` |
| `/verify/` | `verification:verify` |
| `^/verify/q/(?P<serial>…)/?code=…` | `verification:verify_qr` (target of the QR label) |
| `/verify/result/<int:scan_id>/` | `verification:result` |
| `/verify/history/` | `verification:history` (cookie + session) |
| `^/verify/api/status/(?P<serial>…)/$` | `verification:api_status` (JSON) |
| `/verify/reports/`, `/reports/new/`, `/reports/<int:pk>/` | `verification:report_*` |
| `/verify/inspector/` | `verification:inspector_dashboard` |
| `/admin/` | Django Admin |

---

## 5. Useful commands

```bash
python manage.py runserver                 # dev server
python manage.py makemigrations            # after changing models
python manage.py migrate                   # apply migrations
python manage.py createsuperuser           # your own admin
python manage.py setup_roles               # (re)create groups & permissions
python manage.py seed_demo [--reset]       # demo data
python manage.py shell                     # see docs/django_shell_examples.md
python manage.py test                      # 50 automated tests
python manage.py collectstatic             # before production deploy
```

---

## 6. Testing

```bash
python manage.py test -v 2
```

The tests cover models (serial/HMAC generation), the detection engine, the verification flow (PRG, cookies, sessions, auto-flagging, CSRF enforcement), forms validation, signup/login/logout, permissions (403 for non-owners and non-inspectors), regex URLs, custom 404 and template filters.

---

## 7. Production configuration (for the Terraform/VPC phase)

The app already reads everything from environment variables:

```bash
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=<long random string>
DJANGO_ALLOWED_HOSTS=your-domain.com,<load-balancer DNS>
DJANGO_CSRF_TRUSTED_ORIGINS=https://your-domain.com
DB_ENGINE=postgres
DB_HOST=<RDS endpoint in private subnet>
DB_NAME=counterfeit_guard
DB_USER=...
DB_PASSWORD=...
DJANGO_SECURE_COOKIES=False        # only while testing over plain HTTP
DJANGO_SSL_REDIRECT=True           # once HTTPS is set up on the load balancer
DJANGO_HSTS_SECONDS=31536000       # once HTTPS is set up
```

Then:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

* Static files are served by **WhiteNoise**, so no separate static server is needed.
* `/health/` returns `200 {"status":"ok"}` and checks the database. Use it as the ALB target-group health check.
* `SECURE_PROXY_SSL_HEADER` is set for running behind a load balancer.

---

## 8. Syllabus coverage

See **[docs/SYLLABUS_MAPPING.md](docs/SYLLABUS_MAPPING.md)** for a topic-by-topic map (Units I–VI) to the exact files and functions.
