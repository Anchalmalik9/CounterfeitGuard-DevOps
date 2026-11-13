import re

from django.contrib.auth.models import User
from django.test import TestCase

from products.models import SERIAL_REGEX, Category, Manufacturer, Product, ProductUnit, sign


def make_product(username="brand", sku="SKU-0001"):
    user = User.objects.create_user(username, f"{username}@x.com", "Passw0rd!x")
    m = Manufacturer.objects.create(user=user, company_name=f"{username} Ltd", registration_number=f"REG{username.upper()}1",
                                    contact_email=f"{username}@x.com", is_verified=True)
    cat = Category.objects.get_or_create(name="Footwear")[0]
    return Product.objects.create(manufacturer=m, category=cat, name="Runner", sku=sku, mrp=999)


class ProductUnitModelTests(TestCase):
    def setUp(self):
        self.product = make_product()

    def test_serial_and_code_are_generated(self):
        unit = ProductUnit.objects.create(product=self.product, batch_number="B1")
        self.assertRegex(unit.serial_number, rf"^{SERIAL_REGEX}$")
        self.assertEqual(len(unit.secret_code), 8)
        self.assertEqual(unit.signature, sign(unit.serial_number, unit.secret_code))

    def test_serials_are_unique(self):
        serials = {ProductUnit.objects.create(product=self.product, batch_number="B1").serial_number for _ in range(50)}
        self.assertEqual(len(serials), 50)

    def test_check_code(self):
        unit = ProductUnit.objects.create(product=self.product, batch_number="B1")
        self.assertTrue(unit.check_code(unit.secret_code))
        self.assertTrue(unit.check_code(unit.secret_code.lower()))
        self.assertFalse(unit.check_code("WRONGCOD"))
        self.assertFalse(unit.check_code(""))

    def test_category_slug_auto_generated(self):
        self.assertEqual(Category.objects.create(name="Health Care").slug, "health-care")

    def test_queryset_helpers_and_properties(self):
        ProductUnit.objects.create(product=self.product, batch_number="B1", status=ProductUnit.Status.FLAGGED)
        ProductUnit.objects.create(product=self.product, batch_number="B1")
        self.assertEqual(ProductUnit.objects.flagged().count(), 1)
        self.assertEqual(ProductUnit.objects.never_verified().count(), 2)
        self.assertEqual(self.product.unit_count, 2)
        self.assertEqual(self.product.flagged_count, 1)

    def test_verification_path_contains_code(self):
        unit = ProductUnit.objects.create(product=self.product, batch_number="B1")
        self.assertTrue(re.search(unit.secret_code, unit.verification_path()))
