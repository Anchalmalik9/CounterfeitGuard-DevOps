from django.template import Context, Template
from django.test import TestCase, override_settings
from django.urls import reverse


class CorePageTests(TestCase):
    def test_public_pages(self):
        for name in ("core:home", "core:about", "core:how_it_works", "products:list", "verification:verify"):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_health_endpoint(self):
        self.assertEqual(self.client.get(reverse("core:health")).json()["status"], "ok")

    def test_theme_cookie(self):
        resp = self.client.post(reverse("core:set_theme"), {"theme": "dark", "next": "/about/"})
        self.assertRedirects(resp, "/about/")
        self.assertEqual(resp.cookies["cg_theme"].value, "dark")
        self.assertContains(self.client.get("/"), 'data-theme="dark"')

    def test_theme_rejects_open_redirect(self):
        resp = self.client.post(reverse("core:set_theme"), {"theme": "dark", "next": "https://evil.com"})
        self.assertEqual(resp.url, "/")

    def test_response_timing_header(self):
        self.assertIn("X-Response-Time-ms", self.client.get("/"))

    @override_settings(DEBUG=False)
    def test_custom_404(self):
        resp = self.client.get("/definitely-missing/")
        self.assertEqual(resp.status_code, 404)
        self.assertContains(resp, "Page not found", status_code=404)


class TemplateTagTests(TestCase):
    def render(self, text, **ctx):
        return Template("{% load cg_tags %}" + text).render(Context(ctx))

    def test_filters(self):
        self.assertEqual(self.render("{{ v|badge_class }}", v="counterfeit"), "bad")
        self.assertEqual(self.render("{{ v|risk_level }}", v=85), "High")
        self.assertEqual(self.render("{{ v|mask }}", v="ABCDEFGH"), "••••EFGH")
