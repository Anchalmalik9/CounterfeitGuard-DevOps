from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class AuthFlowTests(TestCase):
    def signup(self, role="consumer", username="newbie", email="n@x.com"):
        return self.client.post(reverse("accounts:signup"), {
            "username": username, "email": email, "first_name": "New", "role": role,
            "password1": "Str0ng-Pass!", "password2": "Str0ng-Pass!",
        })

    def test_consumer_signup_logs_in_and_joins_group(self):
        resp = self.signup()
        self.assertRedirects(resp, reverse("accounts:profile"))
        user = User.objects.get(username="newbie")
        self.assertTrue(user.groups.filter(name="Consumers").exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_manufacturer_signup_goes_to_setup(self):
        self.assertRedirects(self.signup(role="manufacturer"), reverse("accounts:manufacturer_setup"))

    def test_duplicate_email_rejected(self):
        self.signup()
        self.client.logout()
        resp = self.signup(username="other")
        self.assertFormError(resp.context["form"], "email", "An account with this email already exists.")

    def test_manufacturer_setup_creates_profile(self):
        self.signup(role="manufacturer")
        resp = self.client.post(reverse("accounts:manufacturer_setup"), {
            "company_name": "Acme", "registration_number": "abc123456", "country": "India", "contact_email": "a@x.com"})
        self.assertRedirects(resp, reverse("products:dashboard"))
        self.assertEqual(User.objects.get(username="newbie").manufacturer.registration_number, "ABC123456")

    def test_login_logout(self):
        User.objects.create_user("u", "u@x.com", "Str0ng-Pass!")
        resp = self.client.post(reverse("accounts:login"), {"username": "u", "password": "Str0ng-Pass!"})
        self.assertRedirects(resp, reverse("accounts:profile"))
        self.assertEqual(self.client.session["login_count"], 1)
        resp = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(resp, reverse("core:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_profile_requires_login(self):
        self.assertEqual(self.client.get(reverse("accounts:profile")).status_code, 302)
