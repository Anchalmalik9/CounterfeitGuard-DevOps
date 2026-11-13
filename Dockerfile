# syntax=docker/dockerfile:1
# ---------------------------------------------------------------------------
# CounterfeitGuard – multi-stage Docker image
#   base    : Python + dependencies + source code
#   test    : runs the full Django test suite (used by Jenkins: --target test)
#   runtime : slim production image, non-root user, gunicorn on port 8000
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN chmod +x docker/entrypoint.sh


# ---------- test stage ----------
FROM base AS test
ENV DJANGO_DEBUG=True DB_ENGINE=sqlite DJANGO_SECRET_KEY=test-only-key
RUN python manage.py check && python manage.py test --noinput


# ---------- runtime stage ----------
FROM base AS runtime

RUN useradd --system --uid 1000 --home-dir /app --shell /usr/sbin/nologin django \
 && DJANGO_DEBUG=False DJANGO_SECRET_KEY=collectstatic-only python manage.py collectstatic --noinput \
 && chown -R django:django /app

USER django
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/', timeout=4).status == 200 else 1)"

ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60", \
     "--access-logfile", "-", "--error-logfile", "-"]
