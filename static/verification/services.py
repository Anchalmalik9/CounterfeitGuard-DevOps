"""Counterfeit-detection engine.

Decision rules
--------------
1. Serial not in the database                    → COUNTERFEIT  (fabricated serial)
2. Serial exists but the secret code is wrong     → COUNTERFEIT  (serial copied from a real box)
3. Unit recalled                                  → SUSPICIOUS
4. Unit already flagged as a likely clone         → SUSPICIOUS
5. Verified more than N times / from many IPs     → SUSPICIOUS   (clone of a real label)
6. Otherwise                                      → GENUINE

A 0–100 risk score is produced alongside the verdict so the UI and inspectors
can rank cases.
"""
import logging
import re
from dataclasses import dataclass

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from products.models import SERIAL_REGEX, ProductUnit

from .models import ScanLog

logger = logging.getLogger("counterfeit_guard")
SERIAL_PATTERN = re.compile(rf"^{SERIAL_REGEX}$")


@dataclass
class VerificationOutcome:
    result: str
    risk_score: int
    reason: str
    unit: ProductUnit | None = None
    scan: ScanLog | None = None


def normalize_serial(raw):
    return (raw or "").strip().upper().replace(" ", "")


def client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def _config(key):
    return settings.COUNTERFEIT_GUARD[key]


def evaluate(serial, code):
    """Pure decision function – no side effects, easy to unit test."""
    serial = normalize_serial(serial)
    if not SERIAL_PATTERN.match(serial):
        return VerificationOutcome(ScanLog.Result.COUNTERFEIT, 100, "Serial number format is invalid.")

    unit = ProductUnit.objects.select_related("product__manufacturer").filter(serial_number=serial).first()
    if unit is None:
        return VerificationOutcome(ScanLog.Result.COUNTERFEIT, 100, "This serial number was never issued by any registered manufacturer.")

    if not unit.check_code(code):
        return VerificationOutcome(
            ScanLog.Result.COUNTERFEIT, 95,
            "The serial exists but the secret code does not match – the label was likely copied from a genuine product.",
            unit,
        )

    if unit.status == ProductUnit.Status.RECALLED:
        return VerificationOutcome(ScanLog.Result.SUSPICIOUS, 70, "This unit has been recalled by the manufacturer.", unit)

    if unit.status == ProductUnit.Status.FLAGGED:
        return VerificationOutcome(
            ScanLog.Result.SUSPICIOUS, 85,
            "This code has been verified from many different devices and is flagged as a likely clone.", unit,
        )

    threshold = _config("SUSPICIOUS_SCAN_THRESHOLD")
    if unit.verify_count >= threshold:
        score = min(60 + 5 * (unit.verify_count - threshold), 90)
        return VerificationOutcome(
            ScanLog.Result.SUSPICIOUS, score,
            f"This code has already been verified {unit.verify_count} times. Genuine products are usually verified once.",
            unit,
        )

    score = 0 if unit.verify_count == 0 else 20 * unit.verify_count
    reason = "Authentic product. First verification." if unit.verify_count == 0 else (
        f"Authentic product. Previously verified {unit.verify_count} time(s)."
    )
    return VerificationOutcome(ScanLog.Result.GENUINE, score, reason, unit)


@transaction.atomic
def verify_and_log(request, serial, code, location=""):
    """Evaluate, persist a ScanLog, update unit counters and auto-flag clones."""
    outcome = evaluate(serial, code)
    unit = outcome.unit
    ip = client_ip(request)

    # Only a correct (serial, code) pair counts as a real verification of the unit.
    if unit is not None and outcome.result != ScanLog.Result.COUNTERFEIT:
        now = timezone.now()
        ProductUnit.objects.filter(pk=unit.pk).update(verify_count=F("verify_count") + 1, last_verified_at=now)
        if unit.first_verified_at is None:
            ProductUnit.objects.filter(pk=unit.pk).update(first_verified_at=now)
        unit.refresh_from_db()

    scan = ScanLog.objects.create(
        unit=unit,
        serial_entered=normalize_serial(serial)[:40],
        result=outcome.result,
        risk_score=outcome.risk_score,
        reason=outcome.reason[:255],
        ip_address=ip,
        user_agent=request.META.get("HTTP_USER_AGENT", "")[:255],
        location=location[:120],
        user=request.user if request.user.is_authenticated else None,
    )
    outcome.scan = scan

    if unit is not None and unit.status not in (ProductUnit.Status.FLAGGED, ProductUnit.Status.RECALLED):
        distinct_ips = (
            ScanLog.objects.filter(unit=unit).exclude(ip_address=None).values("ip_address").distinct().count()
        )
        if distinct_ips >= _config("AUTO_FLAG_DISTINCT_IPS"):
            unit.status = ProductUnit.Status.FLAGGED
            unit.save(update_fields=["status", "updated_at"])
            logger.warning("Unit %s auto-flagged: verified from %s distinct IPs", unit.serial_number, distinct_ips)

    logger.info("Verification %s -> %s (risk %s)", scan.serial_entered, outcome.result, outcome.risk_score)
    return outcome
