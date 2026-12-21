from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from Hr.models import HrProfile

PASSWORD = "BlueHorseRunning42!"


class RegistrationTests(TestCase):
    def test_landing_page_loads(self):
        response = self.client.get(reverse("authuser:landing"))
        self.assertEqual(response.status_code, 200)

    def test_candidate_registration_creates_user_without_hr_profile(self):
        data = {
            "username": "jdoe",
            "email": "jdoe@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        response = self.client.post(reverse("authuser:register_candidate"), data)
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")
        user = User.objects.get(username="jdoe")
        self.assertEqual(user.email, "jdoe@example.com")
        self.assertFalse(HrProfile.objects.filter(user=user).exists())

    def test_hr_registration_creates_hr_profile(self):
        data = {
            "username": "hruser1",
            "email": "hr1@example.com",
            "company": "Acme Ltd",
            "website": "https://acme.example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        response = self.client.post(reverse("authuser:register_hr"), data)
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")
        user = User.objects.get(username="hruser1")
        self.assertTrue(
            HrProfile.objects.filter(user=user, company="Acme Ltd").exists()
        )

    def test_registration_rejects_mismatched_passwords(self):
        data = {
            "username": "jdoe",
            "email": "jdoe@example.com",
            "password1": PASSWORD,
            "password2": "DifferentHorseRunning99!",
        }
        response = self.client.post(reverse("authuser:register_candidate"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="jdoe").exists())

    def test_registration_rejects_duplicate_email(self):
        User.objects.create_user(
            username="first", email="same@example.com", password=PASSWORD
        )
        data = {
            "username": "second",
            "email": "SAME@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        response = self.client.post(reverse("authuser:register_candidate"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="second").exists())

    def test_hr_registration_requires_company(self):
        data = {
            "username": "hruser2",
            "email": "hr2@example.com",
            "company": "",
            "website": "",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        response = self.client.post(reverse("authuser:register_hr"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="hruser2").exists())


class LoginAndAccessTests(TestCase):
    def setUp(self):
        self.candidate = User.objects.create_user(
            username="candidate1", password=PASSWORD
        )
        self.hr_user = User.objects.create_user(username="hruser1", password=PASSWORD)
        HrProfile.objects.create(user=self.hr_user, company="Acme Ltd")
        self.admin = User.objects.create_user(
            username="admin1", password=PASSWORD, is_staff=True
        )

    def test_candidate_login_redirects_to_candidate_dashboard(self):
        response = self.client.post(
            reverse("authuser:login"),
            {"username": "candidate1", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("candidate:dashboard"))

    def test_hr_login_redirects_to_hr_dashboard(self):
        response = self.client.post(
            reverse("authuser:login"),
            {"username": "hruser1", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("Hr:dashboard"))

    def test_admin_login_redirects_to_admin_dashboard(self):
        response = self.client.post(
            reverse("authuser:login"),
            {"username": "admin1", "password": PASSWORD},
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))

    def test_invalid_login_redirects_to_landing_with_modal(self):
        response = self.client.post(
            reverse("authuser:login"),
            {"username": "candidate1", "password": "wrong-password"},
        )
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")

    def test_dashboard_redirect_requires_login(self):
        response = self.client.get(reverse("authuser:dashboard"))
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")

    def test_candidate_cannot_open_hr_dashboard(self):
        self.client.login(username="candidate1", password=PASSWORD)
        response = self.client.get(reverse("Hr:dashboard"), follow=True)
        self.assertRedirects(response, reverse("candidate:dashboard"))

    def test_admin_cannot_open_candidate_dashboard(self):
        self.client.login(username="admin1", password=PASSWORD)
        response = self.client.get(reverse("candidate:dashboard"), follow=True)
        self.assertRedirects(response, reverse("ADMIN:dashboard"))

    def test_logout_requires_post_and_redirects_home(self):
        self.client.login(username="candidate1", password=PASSWORD)
        self.assertEqual(self.client.get(reverse("authuser:logout")).status_code, 405)
        response = self.client.post(reverse("authuser:logout"))
        self.assertRedirects(response, reverse("authuser:landing"))
