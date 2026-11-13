"""Product catalogue models (Unit V - Models, ForeignKeys, ORM).

A *Manufacturer* registers *Products*. For every physical item it produces it
generates a *ProductUnit* with a unique serial number and a secret scratch
code. The pair (serial, code) is signed with HMAC so a counterfeiter who copies
only the serial printed on the box cannot forge a valid verification.
"""
import hashlib
import hmac
import secrets

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

SERIAL_PREFIX = "CG"
SERIAL_REGEX = r"CG-[A-F0-9]{10}"
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I confusion


def generate_serial():
    return f"{SERIAL_PREFIX}-{secrets.token_hex(5).upper()}"


def generate_secret_code(length=8):
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))


def sign(serial, code):
    """HMAC-SHA256 signature binding a serial to its secret code."""
    message = f"{serial}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()[:32]


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Manufacturer(TimeStampedModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="manufacturer")
    company_name = models.CharField(max_length=150, unique=True)
    registration_number = models.CharField(max_length=50, unique=True, help_text="GSTIN / CIN / company reg. no.")
    country = models.CharField(max_length=80, default="India")
    website = models.URLField(blank=True)
    contact_email = models.EmailField()
    is_verified = models.BooleanField(default=False, help_text="Approved by an administrator")

    class Meta:
        ordering = ["company_name"]

    def __str__(self):
        return self.company_name


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("products:category", kwargs={"slug": self.slug})


class Product(TimeStampedModel):
    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.CASCADE, related_name="products")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    name = models.CharField(max_length=150)
    sku = models.CharField("SKU", max_length=40, unique=True)
    description = models.TextField(blank=True)
    mrp = models.DecimalField("MRP (₹)", max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.sku})"

    def get_absolute_url(self):
        return reverse("products:detail", kwargs={"pk": self.pk})

    @property
    def unit_count(self):
        return self.units.count()

    @property
    def flagged_count(self):
        return self.units.filter(status=ProductUnit.Status.FLAGGED).count()


class ProductUnitQuerySet(models.QuerySet):
    def flagged(self):
        return self.filter(status=ProductUnit.Status.FLAGGED)

    def never_verified(self):
        return self.filter(verify_count=0)


class ProductUnit(TimeStampedModel):
    """One physical item, identified by a serial + secret scratch code."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SOLD = "sold", "Sold"
        FLAGGED = "flagged", "Flagged (possible clone)"
        RECALLED = "recalled", "Recalled"

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="units")
    serial_number = models.CharField(max_length=20, unique=True, default=generate_serial, editable=False)
    secret_code = models.CharField(max_length=12, default=generate_secret_code, editable=False)
    signature = models.CharField(max_length=64, editable=False, blank=True)
    batch_number = models.CharField(max_length=40)
    manufactured_on = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    verify_count = models.PositiveIntegerField(default=0)
    first_verified_at = models.DateTimeField(null=True, blank=True)
    last_verified_at = models.DateTimeField(null=True, blank=True)

    objects = ProductUnitQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["serial_number"]), models.Index(fields=["status"])]

    def save(self, *args, **kwargs):
        if not self.signature:
            self.signature = sign(self.serial_number, self.secret_code)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.serial_number

    def get_absolute_url(self):
        return reverse("products:unit_detail", kwargs={"serial": self.serial_number})

    def check_code(self, code):
        """Constant-time check that ``code`` is this unit's secret code."""
        if not code:
            return False
        return hmac.compare_digest(self.signature, sign(self.serial_number, code.strip().upper()))

    def verification_path(self):
        """Path encoded into the QR label printed on the package."""
        return reverse("verification:verify_qr", kwargs={"serial": self.serial_number}) + f"?code={self.secret_code}"
