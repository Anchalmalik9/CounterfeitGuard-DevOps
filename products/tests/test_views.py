from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from products.models import Product, ProductUnit

from .test_models import make_product


class ManufacturerViewTests(TestCase):
    def setUp(self):
        self.product = make_product()
        self.client.login(username="brand", password="Passw0rd!x")

    def test_dashboard_requires_login(self):
        self.client.logout()
        resp = self.client.get(reverse("products:dashboard"))
        self.assertRedirects(resp, f"{reverse('accounts:login')}?next={reverse('products:dashboard')}")

    def test_user_without_profile_redirected_to_setup(self):
        User.objects.create_user("plain", "p@x.com", "Passw0rd!x")
        self.client.login(username="plain", password="Passw0rd!x")
        self.assertRedirects(self.client.get(reverse("products:dashboard")), reverse("accounts:manufacturer_setup"))

    def test_dashboard_renders(self):
        resp = self.client.get(reverse("products:dashboard"))
        self.assertContains(resp, "brand Ltd")
        self.assertTemplateUsed(resp, "products/dashboard.html")
        self.assertTemplateUsed(resp, "base.html")

    def test_create_product_post_redirect(self):
        resp = self.client.post(reverse("products:create"), {"name": "Trail", "sku": "trl-002", "mrp": "1500", "is_active": "on"})
        product = Product.objects.get(sku="TRL-002")  # cleaned to upper-case
        self.assertRedirects(resp, reverse("products:generate_units", args=[product.pk]))

    def test_create_product_validation(self):
        resp = self.client.post(reverse("products:create"), {"name": "Bad", "sku": "x!", "mrp": "-5"})
        self.assertEqual(resp.status_code, 200)
        self.assertFormError(resp.context["form"], "sku", "SKU may only contain letters, digits and hyphens (4–40 chars).")
        self.assertFormError(resp.context["form"], "mrp", "MRP must be greater than zero.")

    def test_generate_units(self):
        resp = self.client.post(reverse("products:generate_units", args=[self.product.pk]),
                                {"quantity": 5, "batch_number": "b-1", "manufactured_on": "2025-01-01"})
        self.assertRedirects(resp, reverse("products:labels", args=[self.product.pk]))
        self.assertEqual(self.product.units.filter(batch_number="B-1").count(), 5)

    def test_other_manufacturer_gets_403(self):
        other = make_product("other", "SKU-9999")
        self.assertEqual(self.client.get(reverse("products:update", args=[other.pk])).status_code, 403)

    def test_regex_url_unit_detail_and_qr(self):
        unit = ProductUnit.objects.create(product=self.product, batch_number="B1")
        self.assertEqual(self.client.get(unit.get_absolute_url()).status_code, 200)
        qr = self.client.get(reverse("products:unit_qr", args=[unit.serial_number]))
        self.assertEqual(qr["Content-Type"], "image/svg+xml")

    def test_malformed_serial_does_not_match_url(self):
        self.assertEqual(self.client.get("/products/unit/not-a-serial/").status_code, 404)

    def test_csv_export(self):
        ProductUnit.objects.create(product=self.product, batch_number="B1")
        resp = self.client.get(reverse("products:export_csv", args=[self.product.pk]))
        self.assertEqual(resp["Content-Type"], "text/csv")
        self.assertIn(b"serial_number,secret_code", resp.content)

    def test_recall_batch(self):
        ProductUnit.objects.create(product=self.product, batch_number="B7")
        self.client.post(reverse("products:recall_batch", args=[self.product.pk]), {"batch_number": "b7"})
        self.assertEqual(self.product.units.get().status, ProductUnit.Status.RECALLED)

    def test_public_catalogue_search(self):
        self.client.logout()
        resp = self.client.get(reverse("products:list"), {"q": "runner"})
        self.assertContains(resp, "Runner")
        self.assertNotContains(self.client.get(reverse("products:list"), {"q": "zzz"}), "SKU-0001")
