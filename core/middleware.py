"""Custom middleware used for debugging/observability (Unit III)."""
import logging
import time

logger = logging.getLogger("counterfeit_guard")


class RequestTimingMiddleware:
    """Logs each request's method, path, status and duration and adds an
    ``X-Response-Time-ms`` header — handy when debugging slow views."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.perf_counter()
        response = self.get_response(request)
        elapsed_ms = (time.perf_counter() - start) * 1000
        response["X-Response-Time-ms"] = f"{elapsed_ms:.1f}"
        logger.debug("%s %s -> %s (%.1f ms)", request.method, request.path, response.status_code, elapsed_ms)
        return response
