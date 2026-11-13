"""Create the three user groups and assign model permissions (Unit V - Groups & Permissions).

    python manage.py setup_roles
"""
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

ROLE_PERMISSIONS = {
    "Consumers": [
        "verification.add_counterfeitreport",
        "verification.view_counterfeitreport",
    ],
    "Manufacturers": [
        "products.add_product", "products.change_product", "products.view_product", "products.delete_product",
        "products.add_productunit", "products.change_productunit", "products.view_productunit",
        "products.change_manufacturer", "products.view_manufacturer",
        "verification.view_scanlog",
    ],
    "Inspectors": [
        "verification.view_counterfeitreport", "verification.change_counterfeitreport",
        "verification.investigate_report", "verification.view_analytics",
        "verification.view_scanlog",
        "products.view_product", "products.view_productunit", "products.change_productunit",
        "products.view_manufacturer",
    ],
}


class Command(BaseCommand):
    help = "Create Consumers / Manufacturers / Inspectors groups with their permissions."

    def handle(self, *args, **options):
        for group_name, perm_codes in ROLE_PERMISSIONS.items():
            group, created = Group.objects.get_or_create(name=group_name)
            perms = []
            for code in perm_codes:
                app_label, codename = code.split(".")
                try:
                    perms.append(Permission.objects.get(content_type__app_label=app_label, codename=codename))
                except Permission.DoesNotExist:
                    if options["verbosity"]:
                        self.stderr.write(self.style.WARNING(f"Permission {code} not found (did you run migrate?)"))
            group.permissions.set(perms)
            verb = "Created" if created else "Updated"
            if options["verbosity"]:
                self.stdout.write(self.style.SUCCESS(f"{verb} group {group_name} with {len(perms)} permissions"))
