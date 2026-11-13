<div align="center">

# 🛡️ CounterfeitGuard

### A system to detect and stop counterfeit products, built with Django

Every physical product gets a **cryptographically signed identity**. Buyers verify it in seconds, brands catch cloned labels automatically, and inspectors act on reports, all from one web app. The app is deployed to AWS with **Terraform**, **Jenkins** and **Docker**.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-IaC-7B42BC?logo=terraform&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20VPC-FF9900?logo=amazonaws&logoColor=white)
![Tests](https://img.shields.io/badge/tests-50%20passing-brightgreen)

[Problem](#-the-problem) · [Goals](#-project-goals) · [Features](#-features) · [How detection works](#-how-detection-works) · [Architecture](#%EF%B8%8F-architecture) · [Ports](#-ports--network-map) · [Run locally](#-run-locally) · [Deploy to AWS](#%EF%B8%8F-deploy-to-aws-terraform--jenkins--docker) · [DevOps](#-devops-toolchain)

</div>

---

## 📌 The problem

Counterfeit medicines, electronics, cosmetics and fashion items harm consumers and cost genuine brands revenue and reputation. Most products carry only a printed serial number or a hologram, and **a counterfeiter can copy both**. A buyer has no reliable way to check what they bought, and a brand has no visibility into where fakes are appearing.

## 💡 The solution

CounterfeitGuard turns every unit a manufacturer produces into a **verifiable digital record**:

1. Each unit gets a unique **serial number** (`CG-1A2B3C4D5E`) plus a hidden **scratch code**, bound together with an **HMAC-SHA256 signature**. Copying the visible serial is useless without the hidden code.
2. A **QR label** on the package leads the buyer to a verification page. The buyer can also type the serial and code by hand.
3. **Every check is logged.** A genuine label that is verified again and again from different devices is a *cloned* label, and the system flags it automatically.
4. Consumers **report** fakes, **inspectors** investigate them, and **brands** see hot spots and recall batches from their dashboard.

---

## 🎯 Project goals

| # | Goal | How it's achieved |
|---|---|---|
| 1 | **Detect** counterfeit products at the point of purchase | Instant **Genuine / Suspicious / Counterfeit** verdict with a 0–100 risk score |
| 2 | **Prevent label cloning** | Secret scratch code + HMAC signature + scan history + automatic flagging |
| 3 | **Mitigate** the spread of fakes | Consumer reports → inspector workflow → batch recall and brand alerts |
| 4 | Give **brands visibility** | Dashboard of verifications, counterfeit attempts and flagged units per product |
| 5 | Cover the **full Django syllabus** (Units I–VI) | Mapped topic by topic in [`docs/SYLLABUS_MAPPING.md`](docs/SYLLABUS_MAPPING.md) |
| 6 | **Production-grade delivery** | Docker images, automated tests, Jenkins CI/CD and AWS infrastructure in Terraform |

---

## ✨ Features

<table>
<tr><td valign="top" width="50%">

**👤 Consumers**
- Verify by QR scan or serial + scratch code
- Clear verdict, risk meter and product details (brand, batch, MRP)
- One-click **"Report this product"** from a bad result
- Track your own reports and see the inspector's decisions
- Personal verification history (cookie + session)

**🏭 Manufacturers**
- Company profile (approved by an admin)
- Add products and generate up to 500 serialised units per batch
- **Printable QR labels** with scratch codes
- CSV export for the packaging line
- Dashboard: genuine, suspicious and counterfeit scans, plus flagged units
- **Recall a whole batch** in one action

</td><td valign="top">

**🕵️ Inspectors**
- Queue of reports filtered by status
- Investigate → *Confirmed* / *Dismissed* with notes
- Most-tried fake serials (finds counterfeit rings)
- Flagged units (cloned labels in circulation)
- Verifications per day for the last 30 days

**🛠️ Admins**
- Full Django Admin: approve brands, bulk-flag or recall units
- Groups and permissions for **Consumers**, **Manufacturers** and **Inspectors**
- Read-only audit log of every verification

**⚙️ Platform**
- Light/dark theme (cookie)
- JSON API for serial status
- `/health/` endpoint for monitoring
- Custom 400/403/404/500 pages

</td></tr>
</table>

---

## 🔍 How detection works

```mermaid
flowchart TD
    A[Buyer enters serial + scratch code<br/>or scans QR] --> B{Serial format valid<br/>and issued?}
    B -- No --> C[❌ COUNTERFEIT<br/>risk 100]
    B -- Yes --> D{HMAC of serial+code<br/>matches?}
    D -- No --> E[❌ COUNTERFEIT<br/>label copied, risk 95]
    D -- Yes --> F{Unit flagged<br/>or recalled?}
    F -- Yes --> G[⚠️ SUSPICIOUS<br/>risk 70–85]
    F -- No --> H{Verified ≥ 3 times<br/>already?}
    H -- Yes --> I[⚠️ SUSPICIOUS<br/>possible clone, risk 60–90]
    H -- No --> J[✅ GENUINE<br/>risk 0–40]
    J & I & G --> K[(ScanLog)]
    K --> L{≥ 4 distinct IPs<br/>for this unit?}
    L -- Yes --> M[🚩 Auto-flag unit]
```

Both thresholds can be changed with environment variables (`CG_SUSPICIOUS_SCAN_THRESHOLD`, `CG_AUTO_FLAG_DISTINCT_IPS`). The engine is in [`verification/services.py`](verification/services.py) and is fully unit tested.

---

## 🏗️ Architecture

### Application

```mermaid
flowchart LR
    U[Browser / Phone] -->|HTTP :80| N[Nginx<br/>reverse proxy]
    N -->|:8000| G[Gunicorn<br/>Django app]
    G -->|:5432| P[(PostgreSQL 16)]
    subgraph Django apps
      direction TB
      core[core<br/>pages · theme · health · errors]
      acc[accounts<br/>signup · login · roles]
      prod[products<br/>brands · products · units · QR]
      ver[verification<br/>engine · scans · reports · inspector]
    end
    G --- core & acc & prod & ver
```

### Cloud deployment (AWS)

```mermaid
flowchart TB
    dev[👩‍💻 Developer] -->|git push| GH[(GitHub repo)]
    subgraph AWS["AWS · ap-south-1"]
      subgraph VPC["VPC 10.0.0.0/16"]
        IGW[Internet Gateway]
        subgraph PUB1["Public subnet 10.0.1.0/24 (AZ-a)"]
          APP["🖥️ App EC2 (t3.small)<br/>10.0.1.10 + Elastic IP<br/>Docker: nginx · django · postgres"]
        end
        subgraph PUB2["Public subnet 10.0.2.0/24 (AZ-b)"]
          JEN["🔧 Jenkins EC2 (t3.medium)<br/>Elastic IP<br/>Jenkins + Docker"]
        end
        subgraph PRIV["Private subnets 10.0.11.0/24 · 10.0.12.0/24"]
          RDS["(reserved for RDS)"]
        end
      end
    end
    GH -->|poll / webhook| JEN
    JEN -->|"SSH :22 over private IP<br/>docker load + compose up"| APP
    users[🌍 Users] -->|HTTP :80| IGW --> APP
    admin[🔑 Admin] -->|":8080 Jenkins UI · :22 SSH"| IGW --> JEN
```

### CI/CD pipeline ([`Jenkinsfile`](Jenkinsfile))

```mermaid
flowchart LR
    A[Checkout] --> B[Pre-flight] --> C["Test<br/>docker build --target test<br/>(50 tests)"] --> D["Build image<br/>--target runtime"] --> E["Ship<br/>docker save | ssh docker load"] --> F["Deploy<br/>docker compose up -d"] --> G["Smoke test<br/>GET /health/"]
```

No container registry or manual credentials are needed. Terraform puts an SSH deploy key and the target address on the Jenkins server, and the image travels over the private VPC network.

---

## 🔌 Ports & network map

| Port | Service | Where it runs | Who can reach it |
|---|---|---|---|
| **80** | Nginx (public website) | App EC2 → `nginx` container | 🌍 Everyone |
| **443** | HTTPS (reserved for a future certificate) | App EC2 | 🌍 Everyone (open in SG, unused until TLS is added) |
| **8000** | Gunicorn / Django | App EC2 → `web` container | 🔒 Docker network only (Nginx → web) |
| **5432** | PostgreSQL | App EC2 → `db` container | 🔒 Docker network only, never published |
| **22** | SSH | App EC2 | 🔑 `admin_cidr` + Jenkins security group |
| **8080** | Jenkins UI + GitHub webhooks | Jenkins EC2 | `jenkins_allowed_cidr` (default: everyone) |
| **22** | SSH | Jenkins EC2 | 🔑 `admin_cidr` |
| **8000** | `runserver` (local development only) | Your laptop | localhost |

---

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, **Django 5.2**, Gunicorn |
| Database | SQLite (local dev), **PostgreSQL 16** (Docker / production) |
| Frontend | Django Template Language, custom CSS (light/dark, print styles), SVG QR codes (`qrcode`) |
| Static files | WhiteNoise (compressed and hashed) |
| Security | HMAC-SHA256, CSRF protection, IMDSv2, encrypted EBS, non-root container, IP-spoof-safe proxy headers |
| Containers | Docker multi-stage build (`test` + `runtime`), Docker Compose, Nginx |
| CI/CD | **Jenkins** declarative pipeline |
| Infrastructure | **Terraform**: VPC, subnets, IGW, route tables, security groups, EC2, Elastic IPs, key pairs |
| Cloud | **AWS** EC2 (Ubuntu 24.04 LTS), VPC |

---

## 📂 Project structure

```
counterfeit-detector/
├── config/                     # Django project: settings (env-driven), root URLs, WSGI/ASGI
├── core/                       # Home/about pages, theme cookie, /health/, error handlers
│   ├── middleware.py           #   request timing (debugging)
│   ├── context_processors.py   #   theme + role flags for every template
│   ├── templatetags/cg_tags.py #   custom filters & tags
│   └── management/commands/    #   setup_roles, seed_demo
├── accounts/                   # Sign-up with role, login/logout, profile, manufacturer profile
├── products/                   # Manufacturer, Category, Product, ProductUnit · dashboard · QR · CSV
├── verification/               # Detection engine, ScanLog, CounterfeitReport, inspector dashboard
├── templates/                  # base.html + per-app templates + partials + error pages
├── static/css/style.css
├── docs/
│   ├── SYLLABUS_MAPPING.md     # every syllabus topic → file/function
│   └── django_shell_examples.md
│
├── Dockerfile                  # multi-stage: base → test → runtime
├── docker/entrypoint.sh        # wait for DB → migrate → (seed) → gunicorn
├── docker-compose.yml          # db (postgres) + web (django) + nginx
├── nginx/nginx.conf            # reverse proxy :80 → web:8000
├── Jenkinsfile                 # CI/CD pipeline
│
└── terraform/                  # AWS infrastructure
    ├── versions.tf             #   providers + default tags
    ├── variables.tf            #   all inputs (region, CIDRs, instance types…)
    ├── vpc.tf                  #   VPC, 2 public + 2 private subnets, IGW, route tables
    ├── security.tf             #   security groups (ports table above)
    ├── compute.tf              #   AMI, key pairs, secrets, Elastic IPs, App EC2, Jenkins EC2
    ├── outputs.tf              #   URLs, SSH commands, Jenkins unlock command
    ├── terraform.tfvars.example
    └── templates/              #   EC2 user-data: app_user_data / jenkins_user_data
```

### Data model

```mermaid
erDiagram
    USER ||--o| MANUFACTURER : "owns"
    MANUFACTURER ||--o{ PRODUCT : "registers"
    CATEGORY ||--o{ PRODUCT : "groups"
    PRODUCT ||--o{ PRODUCT_UNIT : "serialised as"
    PRODUCT_UNIT ||--o{ SCAN_LOG : "verified in"
    USER ||--o{ SCAN_LOG : "performs"
    SCAN_LOG ||--o{ COUNTERFEIT_REPORT : "evidence for"
    USER ||--o{ COUNTERFEIT_REPORT : "files / investigates"
```

---

## 🚀 Run locally

### Option A: Python only (fastest, SQLite)

```bash
git clone https://github.com/Anchalmalik9/counterfeit-detector.git
cd counterfeit-detector

python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                 # Windows: copy .env.example .env
python manage.py migrate             # creates tables + Consumers/Manufacturers/Inspectors groups
python manage.py seed_demo           # demo users, brand, 3 products, 45 units
python manage.py runserver
```

Open **http://127.0.0.1:8000**. `seed_demo` prints a real serial and scratch code you can verify straight away.

> `psycopg2-binary` is only needed for PostgreSQL. If it won't install on your machine, remove it from `requirements.txt` for SQLite-only development.

### Option B: Docker Compose (same stack as production)

```bash
cp .env.example .env                 # set DB_PASSWORD
docker compose up --build
```

Open **http://localhost**. Compose starts PostgreSQL, runs the migrations, loads demo data (`SEED_DEMO=true`) and serves the app through Nginx.

| Command | Purpose |
|---|---|
| `docker compose logs -f web` | Follow the application logs |
| `docker compose exec web python manage.py createsuperuser` | Create your own admin |
| `docker compose exec web python manage.py shell` | Django shell against PostgreSQL |
| `docker build --target test .` | Run the test suite inside Docker |
| `docker compose down` / `down -v` | Stop / stop **and delete the database** |

### 🔑 Demo accounts

| Username | Password | Role | Try |
|---|---|---|---|
| `admin` | `Admin@12345` | Superuser | `/admin/` |
| `brand_demo` | `Brand@12345` | Manufacturer | Brand dashboard → product → **Print labels** |
| `inspector` | `Inspect@12345` | Inspector | **Inspector** menu |
| `consumer` | `Consumer@12345` | Consumer | Verify → report a fake |

> ⚠️ Change these passwords, or set `SEED_DEMO=false`, for anything beyond a demo.

### 🧪 5-minute walkthrough

1. Log in as **brand_demo** → **Brand dashboard** → open *Stride Runner Pro* → **Print labels**. Hover over a grey box to reveal the scratch code.
2. In a private window, go to **Verify** and enter that serial and code → ✅ **Genuine**.
3. Verify the same code 3 more times → ⚠️ **Suspicious**. After 4 different IPs the unit is 🚩 **Flagged**.
4. Verify `CG-0000000000` → ❌ **Counterfeit** → **Report this product**.
5. Log in as **inspector** → **Inspector** → open the report → set it to *Confirmed counterfeit*.

---

## ☁️ Deploy to AWS (Terraform + Jenkins + Docker)

### What Terraform creates

| Resource | Details |
|---|---|
| **VPC** | `10.0.0.0/16`, DNS hostnames on |
| **Subnets** | 2 public (`10.0.1.0/24`, `10.0.2.0/24`) in 2 AZs; 2 private (`10.0.11.0/24`, `10.0.12.0/24`) reserved for RDS |
| **Internet Gateway + route tables** | Public subnets route `0.0.0.0/0` → IGW; private subnets have no internet route |
| **Security groups** | Jenkins SG (22, 8080) and App SG (80, 443, 22 from admin and Jenkins) |
| **App EC2** | Ubuntu 24.04, `t3.small`, fixed private IP `10.0.1.10`, Docker + Compose, production `.env` with generated secrets |
| **Jenkins EC2** | Ubuntu 24.04, `t3.medium`, Java 21 + Jenkins LTS + Docker, deploy key and target pre-configured |
| **Elastic IPs** | Stable public IPs for both servers |
| **Key pairs** | Admin SSH key (saved as `terraform/counterfeit-guard-dev-key.pem`) and a separate Jenkins→App deploy key |
| **Hardening** | IMDSv2 required, encrypted gp3 volumes, swap file, DB and gunicorn never exposed |

### Prerequisites

- An AWS account and an IAM user/role with EC2 + VPC permissions
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) configured (`aws configure`)
- [Terraform](https://developer.hashicorp.com/terraform/install) ≥ 1.5
- This repository on GitHub (public, or add credentials in the Jenkins job)

### Step 1: Provision the infrastructure

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars → set admin_cidr to YOUR_IP/32  (curl -s https://checkip.amazonaws.com)

terraform init
terraform plan
terraform apply          # type "yes"; takes ~2 minutes
```

Terraform prints everything you need:

```
app_url                          = "http://13.xxx.xxx.xxx"
jenkins_url                      = "http://3.xxx.xxx.xxx:8080"
jenkins_initial_password_command = "ssh -i ./counterfeit-guard-dev-key.pem ubuntu@3.xxx... 'sudo cat …'"
ssh_app                          = "ssh -i ./counterfeit-guard-dev-key.pem ubuntu@13.xxx…"
```

> ⏳ The servers keep installing software for **3–5 minutes after** `apply` finishes. Follow progress with `sudo tail -f /var/log/user-data.log` on either server.

### Step 2: Unlock Jenkins

1. Run the `jenkins_initial_password_command` from the output and copy the password.
2. Open `jenkins_url`, paste the password and choose **Install suggested plugins**.
3. Create your admin user.

### Step 3: Create the pipeline job

1. **New Item** → name `counterfeit-guard` → **Pipeline** → OK
2. **Pipeline** section → Definition: **Pipeline script from SCM**
   - SCM: **Git**
   - Repository URL: `https://github.com/Anchalmalik9/counterfeit-detector.git`
   - Branch: `*/main`
   - Script Path: `Jenkinsfile`
3. **Save** → **Build Now**

The first build runs: **Checkout → Pre-flight → Test → Build image → Ship → Deploy → Smoke test**. When it's green, open `app_url` 🎉

After the first build, Jenkins checks GitHub every 5 minutes and deploys every new commit to `main`. For instant deploys, add a GitHub webhook pointing at `http://<jenkins-ip>:8080/github-webhook/` (Settings → Webhooks, content type `application/json`).

### Step 4: Manage the running app

```bash
ssh -i terraform/counterfeit-guard-dev-key.pem ubuntu@<app-ip>
cd /opt/counterfeit-guard
docker compose ps                                        # container status
docker compose logs -f web                               # app logs
docker compose exec web python manage.py createsuperuser # your own admin
```

### Cleaning up (avoid charges)

```bash
cd terraform
terraform destroy
```

> 💰 EC2 instances and Elastic IPs are billed while they exist. Stop or destroy them when you're not demonstrating the project.

---

## 🔧 Configuration

All settings come from environment variables (`.env` locally; written to `/opt/counterfeit-guard/.env` by Terraform in production).

| Variable | Default | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | dev key | **Must** be secret in production (Terraform generates it) |
| `DJANGO_DEBUG` | `True` | `False` in production |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names / IPs |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | – | e.g. `http://13.x.x.x` |
| `DJANGO_SECURE_COOKIES` | `True` | Set `False` while serving over plain HTTP |
| `DJANGO_SSL_REDIRECT` / `DJANGO_HSTS_SECONDS` | `False` / `0` | Enable after adding HTTPS |
| `DB_ENGINE` | `sqlite` | `postgres` for Docker / production |
| `DB_NAME` / `DB_USER` / `DB_PASSWORD` / `DB_HOST` / `DB_PORT` | – | PostgreSQL connection |
| `SEED_DEMO` | `true` | Load demo data on container start |
| `HTTP_PORT` | `80` | Host port Nginx publishes |
| `CG_SUSPICIOUS_SCAN_THRESHOLD` | `3` | Verifications before a genuine code turns Suspicious |
| `CG_AUTO_FLAG_DISTINCT_IPS` | `4` | Distinct IPs before a unit is auto-flagged |

Terraform inputs are documented in [`terraform/variables.tf`](terraform/variables.tf).

---

## 🗺️ Main URLs

| URL | Purpose |
|---|---|
| `/` | Home + live statistics |
| `/verify/` | Verify a product (POST → redirect → result) |
| `/verify/q/<serial>/?code=…` | QR-label landing page |
| `/verify/result/<id>/` | Verdict page |
| `/verify/history/` | Your recent checks (cookie + session) |
| `/verify/reports/` · `/verify/reports/new/` | Your counterfeit reports |
| `/verify/inspector/` | Inspector dashboard |
| `/verify/api/status/<serial>/` | JSON status of a serial |
| `/products/` | Public catalogue with search |
| `/products/dashboard/` | Manufacturer dashboard |
| `/products/<id>/labels/` · `/products/<id>/export.csv` | Printable QR labels / CSV |
| `/accounts/signup/` · `/accounts/login/` · `/accounts/profile/` | Authentication |
| `/admin/` | Django Admin |
| `/health/` | `{"status":"ok","database":true}` for monitoring |

---

## ✅ Testing

```bash
python manage.py test            # locally
docker build --target test .     # inside Docker (what Jenkins runs)
```

There are **50 tests** covering: serial/HMAC generation · the detection engine (every verdict) · the verification flow (PRG, cookies, sessions) · automatic clone flagging · **CSRF enforcement** · form validation · sign-up/login/logout · role permissions (403s) · regex URLs · custom 404 · template filters.

---

## 🔐 Security highlights

- Scratch codes are checked with a **constant-time HMAC comparison**, so a copied serial alone never verifies.
- Nginx **overwrites** `X-Forwarded-For`, so clients can't fake their IP to avoid clone detection.
- CSRF tokens on every POST form; logout is POST-only.
- Verification results are visible only to the browser session (or user) that created them.
- Containers run as a **non-root** user; PostgreSQL and Gunicorn are never exposed to the internet.
- EC2: IMDSv2 only, encrypted disks, SSH limited to `admin_cidr`, separate deploy key for Jenkins.
- Secrets (`SECRET_KEY`, DB password) are generated by Terraform and never committed. `.env`, `*.tfvars`, `*.tfstate` and `*.pem` are git-ignored.

---

## 🩺 Troubleshooting

| Symptom | Fix |
|---|---|
| Jenkins page doesn't load right after `apply` | Wait 3–5 minutes; check `sudo tail -f /var/log/user-data.log` on the Jenkins server |
| Pipeline fails at **Pre-flight** | The bootstrap hasn't finished, or `/var/lib/jenkins/deploy.env` is missing; re-check the user-data log |
| `permission denied … docker.sock` in Jenkins | `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins` |
| Pipeline fails at **Ship** with SSH timeout | The app server is still booting, or the App SG lost the "SSH from Jenkins" rule |
| `Bad Request (400)` in the browser | The host isn't in `DJANGO_ALLOWED_HOSTS`; edit `/opt/counterfeit-guard/.env`, then `docker compose up -d` |
| Can't stay logged in over HTTP | `DJANGO_SECURE_COOKIES=False` must be set until HTTPS is configured |
| `CSRF verification failed` | Add `http://<your-ip-or-domain>` to `DJANGO_CSRF_TRUSTED_ORIGINS` |
| SSH `UNPROTECTED PRIVATE KEY FILE` | `chmod 400 terraform/*.pem` |

---

## 🚀 DevOps toolchain

The project is deployed with five DevOps tools.

<table>
<tr>
<td align="center" width="20%"><img src="https://img.shields.io/badge/-Terraform-7B42BC?logo=terraform&logoColor=white&style=for-the-badge" alt="Terraform"/></td>
<td align="center" width="20%"><img src="https://img.shields.io/badge/-AWS%20VPC-FF9900?logo=amazonaws&logoColor=white&style=for-the-badge" alt="AWS VPC"/></td>
<td align="center" width="20%"><img src="https://img.shields.io/badge/-AWS%20EC2-FF9900?logo=amazonec2&logoColor=white&style=for-the-badge" alt="AWS EC2"/></td>
<td align="center" width="20%"><img src="https://img.shields.io/badge/-Jenkins-D24939?logo=jenkins&logoColor=white&style=for-the-badge" alt="Jenkins"/></td>
<td align="center" width="20%"><img src="https://img.shields.io/badge/-Docker-2496ED?logo=docker&logoColor=white&style=for-the-badge" alt="Docker"/></td>
</tr>
</table>

| Tool | Role in this project | Configured in |
|---|---|---|
| **Terraform** | Creates the entire AWS setup from code (the VPC and both EC2 instances) with `terraform apply`, and removes it with `terraform destroy`. | [`terraform/`](terraform) |
| **AWS VPC** | Private network `10.0.0.0/16` with 2 public subnets (for the EC2 instances), 2 private subnets, an internet gateway, route tables and security groups that control which ports are open. | [`terraform/vpc.tf`](terraform/vpc.tf), [`terraform/security.tf`](terraform/security.tf) |
| **AWS EC2** | Two Ubuntu 24.04 instances inside the VPC: a **Jenkins server** (`t3.medium`) and an **App server** (`t3.small`) that runs the application in Docker. | [`terraform/compute.tf`](terraform/compute.tf) |
| **Jenkins** | CI/CD pipeline that tests, builds and deploys the project to the App EC2 instance automatically. | [`Jenkinsfile`](Jenkinsfile) |
| **Docker** | Packages the application into an image. The test stage must pass before the production image is built. On the App server it runs the app, the database and the web proxy as containers. | [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) |

### How they work together

```mermaid
flowchart LR
    T["Terraform"] -->|creates| V["AWS VPC"]
    V --> J["EC2: Jenkins server"]
    V --> A["EC2: App server"]
    J -->|"1. test in Docker<br/>2. build Docker image<br/>3. deploy"| A
    A --> L["🌍 Live application (port 80)"]
```

1. **Terraform** creates the **VPC** and launches two **EC2** instances inside it.
2. **Jenkins** (on the first EC2 instance) runs the tests inside **Docker** and builds the Docker image.
3. Jenkins sends the image to the App **EC2** instance over the VPC's private network and starts the containers.
4. Jenkins checks the health endpoint, and the application is live on port 80.

### Key commands

```bash
# Terraform: create / inspect / remove the VPC and EC2 instances
terraform init && terraform plan && terraform apply
terraform output
terraform destroy

# Docker
docker build --target test .        # run the tests in Docker
docker compose up --build           # run the app in Docker

# Jenkins
# Open the Jenkins job and click "Build Now"
```

---

## 🛣️ Roadmap

- [ ] HTTPS with Let's Encrypt or an AWS Application Load Balancer + ACM
- [ ] Move PostgreSQL to **Amazon RDS** in the private subnets (already provisioned)
- [ ] Remote Terraform state in S3 with locking
- [ ] Image-based counterfeit detection (packaging photo similarity)
- [ ] Geo-velocity checks (same code verified in two distant cities within minutes)
- [ ] Mobile-friendly PWA scanner

---

<div align="center">

Built with ❤️ using Django · Docker · Jenkins · Terraform · AWS

</div>
