# syntax=docker/dockerfile:1

# ---------------------------------------------------------
# Base image: Python and application dependencies
# ---------------------------------------------------------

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


# ---------------------------------------------------------
# Test stage: Django checks and automated tests
# Used by Jenkins: docker build --target test
# ---------------------------------------------------------

FROM base AS test

ENV DJANGO_DEBUG=True \
    DB_ENGINE=sqlite \
    DJANGO_SECRET_KEY=test-only-key

RUN python manage.py check \
    && python manage.py test --noinput


# ---------------------------------------------------------
# Runtime stage: production application
# ---------------------------------------------------------

FROM base AS runtime

# Create a non-root application user.
RUN useradd \
    --system \
    --uid 1000 \
    --home-dir /app \
    --shell /usr/sbin/nologin \
    django

# Collect static files during image creation.
RUN DJANGO_DEBUG=False \
    DJANGO_SECRET_KEY=collectstatic-only \
    python manage.py collectstatic --noinput

# Give the application user access to application files.
RUN chown -R django:django /app

USER django

EXPOSE 8000

# Check application and database availability.
HEALTHCHECK \
    --interval=30s \
    --timeout=5s \
    --start-period=40s \
    --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health/', timeout=4).status == 200 else 1)"

# Start Gunicorn with two workers to conserve RAM.
ENTRYPOINT ["/app/docker/entrypoint.sh"]

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--timeout", "60", "--access-logfile", "-", "--error-logfile", "-"]