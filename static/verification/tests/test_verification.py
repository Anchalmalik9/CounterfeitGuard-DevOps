import json

from django.contrib.auth.models import Group, User
from django.test import TestCase, override_settings
from django.urls import reverse

from products.models import ProductUnit
from products.tests.test_models import make_product
from verification import services
from verification.models import CounterfeitReport, ScanLog


class EvaluateTests(TestCase):
    def setUp(self):
        self.unit = ProductUnit.objects.create(product=make_product(), batch_number="B1")

    def test_genuine(self):
        out = services.evaluate(self.unit.serial_number, self.unit.secret_code)
        self.assertEqual(out.result, ScanLog.Result.GENUINE)
        self.assertEqual(out.risk_score, 0)

    def test_unknown_serial_is_counterfeit(self):
        self.assertEqual(services.evaluate("CG-0000000000", "ABCDEFGH").result, ScanLog.Result.COUNTERFEIT)

    def test_bad_format_is_counterfeit(self):
        self.assertEqual(services.evaluate("hello", "x").result, ScanLog.Result.COUNTERFEIT)

    def test_wrong_code_is_counterfeit(self):
        out = services.evaluate(self.unit.serial_number, "WRONGXXX")
        self.assertEqual(out.result, ScanLog.Result.COUNTERFEIT)
        self.assertEqual(out.unit, self.unit)

    def test_recalled_is_suspicious(self):
        self.unit.status = ProductUnit.Status.RECALLED
        self.unit.save()
        self.assertEqual(services.evaluate(self.unit.serial_number, self.unit.secret_code).result, ScanLog.Result.SUSPICIOUS)

    @override_settings(COUNTERFEIT_GUARD={"SUSPICIOUS_SCAN_THRESHOLD": 2, "AUTO_FLAG_DISTINCT_IPS": 99,
                                          "RECENT_COOKIE_NAME": "r", "RECENT_COOKIE_MAX": 5})
    def test_over_verified_is_suspicious(self):
        self.unit.verify_count = 2
        self.unit.save()
        self.assertEqual(services.evaluate(self.unit.serial_number, self.unit.secret_code).result, ScanLog.Result.SUSPICIOUS)


class VerifyViewTests(TestCase):
    def setUp(self):
        self.unit = ProductUnit.objects.create(product=make_product(), batch_number="B1")

    def post(self, serial, code, ip="10.0.0.1"):
        return self.client.post(reverse("verification:verify"), {"serial_number": serial, "secret_code": code},
                                REMOTE_ADDR=ip)

    def test_get_prefills_from_query_string(self):
        resp = self.client.get(reverse("verification:verify"), {"serial": self.unit.serial_number})
        self.assertContains(resp, self.unit.serial_number)

    def test_post_redirects_to_result_and_sets_session_and_cookie(self):
        resp = self.post(self.unit.serial_number, self.unit.secret_code)
        scan = ScanLog.objects.get()
        self.assertRedirects(resp, reverse("verification:result", args=[scan.pk]))
        self.assertEqual(self.client.session["verification_count"], 1)
        self.assertIn(self.unit.serial_number, json.loads(resp.cookies["cg_recent_serials"].value))
        page = self.client.get(resp.url)
        self.assertContains(page, "Genuine")
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.verify_count, 1)

    def test_counterfeit_attempt_does_not_increment_unit(self):
        self.post(self.unit.serial_number, "BADCODE1")
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.verify_count, 0)
        self.assertEqual(ScanLog.objects.get().result, ScanLog.Result.COUNTERFEIT)

    def test_invalid_form_shows_errors(self):
        resp = self.post("garbage", "")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.context["form"].errors)

    def test_auto_flag_after_many_distinct_ips(self):
        for i in range(4):
            self.post(self.unit.serial_number, self.unit.secret_code, ip=f"10.0.0.{i}")
        self.unit.refresh_from_db()
        self.assertEqual(self.unit.status, ProductUnit.Status.FLAGGED)

    def test_result_page_private_to_other_browsers(self):
        resp = self.post(self.unit.serial_number, self.unit.secret_code)
        self.client.cookies.clear()
        self.assertEqual(self.client.get(resp.url).status_code, 403)

    def test_qr_landing_page(self):
        resp = self.client.get(self.unit.verification_path())
        self.assertContains(resp, "QR label detected")

    def test_csrf_is_enforced(self):
        from django.test import Client
        client = Client(enforce_csrf_checks=True)
        resp = client.post(reverse("verification:verify"), {"serial_number": self.unit.serial_number, "secret_code": "X"})
        self.assertEqual(resp.status_code, 403)

    def test_api_status(self):
        resp = self.client.get(reverse("verification:api_status", args=[self.unit.serial_number]))
        self.assertTrue(resp.json()["registered"])
        self.assertEqual(self.client.get(reverse("verification:api_status", args=["CG-0000000000"])).status_code, 404)


class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("buyer", "b@x.com", "Passw0rd!x")
        self.client.login(username="buyer", password="Passw0rd!x")
        self.valid = {"product_name": "Runner", "seller_name": "Shady Shop", "purchase_location": "Chennai",
                      "purchase_date": "2025-01-01", "price_paid": "500", "description": "The stitching is poor and logo is blurred."}

    def test_report_requires_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse("verification:report_create")).status_code, 302)

    def test_create_report_prg(self):
        resp = self.client.post(reverse("verification:report_create"), self.valid)
        report = CounterfeitReport.objects.get()
        self.assertRedirects(resp, report.get_absolute_url())
        self.assertEqual(report.reporter, self.user)

    def test_report_validation(self):
        bad = dict(self.valid, purchase_date="2999-01-01", price_paid="0", description="fake", serial_number="nope")
        form = self.client.post(reverse("verification:report_create"), bad).context["form"]
        for field in ("purchase_date", "price_paid", "description", "serial_number"):
            self.assertIn(field, form.errors)

    def test_inspector_can_review_but_consumer_cannot(self):
        self.client.post(reverse("verification:report_create"), self.valid)
        report = CounterfeitReport.objects.get()
        self.assertEqual(self.client.get(reverse("verification:inspector_dashboard")).status_code, 403)

        inspector = User.objects.create_user("insp", "i@x.com", "Passw0rd!x")
        inspector.groups.add(Group.objects.get(name="Inspectors"))
        self.client.login(username="insp", password="Passw0rd!x")
        self.assertContains(self.client.get(reverse("verification:inspector_dashboard")), "Shady Shop")
        self.client.post(report.get_absolute_url(), {"status": "confirmed", "inspector_notes": "Seller raided."})
        report.refresh_from_db()
        self.assertEqual(report.status, "confirmed")
        self.assertEqual(report.assigned_to, inspector)
