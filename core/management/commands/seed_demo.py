"""Populate the database with demo data so the app can be shown immediately.

    python manage.py seed_demo
    python manage.py seed_demo --reset   # wipe demo data first

Creates:
  admin / Admin@12345         superuser
  inspector / Inspect@12345   Inspectors group
  brand_demo / Brand@12345    manufacturer "Stride Footwear Pvt Ltd"
  consumer / Consumer@12345   Consumers group
"""
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction

from products.models import Category, Manufacturer, Product, ProductUnit

DEMO_USERS = ["admin", "inspector", "brand_demo", "consumer"]


class Command(BaseCommand):
    help = "Create demo users, manufacturer, products and serialised units."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing demo data first")

    @transaction.atomic
    def handle(self, *args, **opts):
        call_command("setup_roles", verbosity=0)
        if opts["reset"]:
            User.objects.filter(username__in=DEMO_USERS).delete()
            self.stdout.write("Demo data removed.")

        admin, created = User.objects.get_or_create(username="admin", defaults={"email": "admin@example.com", "is_staff": True, "is_superuser": True})
        if created:
            admin.set_password("Admin@12345")
            admin.save()

        inspector = self._user("inspector", "Inspect@12345", "Inspectors", is_staff=True)
        brand_user = self._user("brand_demo", "Brand@12345", "Manufacturers")
        self._user("consumer", "Consumer@12345", "Consumers")

        manufacturer, _ = Manufacturer.objects.get_or_create(
            user=brand_user,
            defaults=dict(company_name="Stride Footwear Pvt Ltd", registration_number="U19201TN2020PTC1",
                          country="India", website="https://example.com", contact_email="brand@example.com", is_verified=True),
        )

        categories = {name: Category.objects.get_or_create(name=name)[0]
                      for name in ["Footwear", "Electronics", "Cosmetics", "Pharmaceuticals"]}

        catalogue = [
            ("Stride Runner Pro", "STR-RUN-001", "Footwear", "4999.00"),
            ("Stride Trail X", "STR-TRL-002", "Footwear", "6499.00"),
            ("Stride Power Bank 20K", "STR-PB-020", "Electronics", "1899.00"),
        ]
        for name, sku, cat, mrp in catalogue:
            product, created = Product.objects.get_or_create(
                sku=sku, defaults=dict(manufacturer=manufacturer, name=name, category=categories[cat],
                                       mrp=Decimal(mrp), description=f"Official {name} by Stride."))
            if created:
                for _ in range(15):
                    ProductUnit.objects.create(product=product, batch_number="B2026-11-A")

        unit = ProductUnit.objects.filter(product__manufacturer=manufacturer).order_by("pk").first()
        self.stdout.write(self.style.SUCCESS("Demo data ready."))
        self.stdout.write(f"  Try verifying → serial {unit.serial_number}  code {unit.secret_code}")
        self.stdout.write("  Logins: admin/Admin@12345 · inspector/Inspect@12345 · brand_demo/Brand@12345 · consumer/Consumer@12345")

    def _user(self, username, password, group, is_staff=False):
        user, created = User.objects.get_or_create(username=username, defaults={"email": f"{username}@example.com", "is_staff": is_staff})
        if created:
            user.set_password(password)
            user.save()
        user.groups.add(Group.objects.get(name=group))
        return user
