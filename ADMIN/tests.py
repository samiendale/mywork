from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from candidate.models import Application
from Hr.models import HrProfile, Job

PASSWORD = "BlueHorseRunning42!"


def make_job(hr, title="Backend Developer"):
    return Job.objects.create(
        hr=hr,
        title=title,
        company="Acme Ltd",
        location="Remote",
        salary_low=30000,
        salary_high=50000,
        deadline=timezone.localdate() + timedelta(days=10),
        description="Build and maintain web applications with Django.",
    )


class AdminDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin1",
            password=PASSWORD,
            is_staff=True,
            is_superuser=True,
        )
        cls.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr, company="Acme Ltd")
        cls.candidate = User.objects.create_user(
            username="cand1", email="cand1@example.com", password=PASSWORD
        )
        cls.other_candidate = User.objects.create_user(
            username="cand2", password=PASSWORD
        )
        cls.job = make_job(cls.hr)
        cls.job.apply_count = 1
        cls.job.save(update_fields=["apply_count"])
        cls.application = Application.objects.create(
            candidate=cls.candidate,
            job=cls.job,
            passing_year=2024,
            years_experience=2,
            resume="resumes/cand1.pdf",
            status=Application.STATUS_PENDING,
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def test_dashboard_shows_stats_and_moderation_lists(self):
        response = self.client.get(reverse("ADMIN:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["stats"],
            {"users": 4, "hr": 1, "jobs": 1, "applications": 1},
        )
        for text in (
            "admin1",
            "hr1",
            "cand1",
            "cand2",
            "Acme Ltd",
            "Backend Developer",
            "Protected",
        ):
            self.assertContains(response, text)

    def test_anonymous_and_non_admin_are_blocked(self):
        self.client.logout()
        response = self.client.get(reverse("ADMIN:dashboard"))
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")
        self.client.force_login(self.candidate)
        response = self.client.get(reverse("ADMIN:dashboard"), follow=True)
        self.assertRedirects(response, reverse("candidate:dashboard"))
        self.client.force_login(self.hr)
        response = self.client.get(reverse("ADMIN:dashboard"), follow=True)
        self.assertRedirects(response, reverse("Hr:dashboard"))

    def test_admin_can_delete_candidate_and_apply_count_is_synced(self):
        response = self.client.post(
            reverse("ADMIN:delete_user", args=[self.candidate.pk]), follow=True
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertContains(response, "was deleted")
        self.assertFalse(User.objects.filter(pk=self.candidate.pk).exists())
        self.assertFalse(Application.objects.filter(pk=self.application.pk).exists())
        self.job.refresh_from_db()
        self.assertEqual(self.job.apply_count, 0)

    def test_admin_cannot_delete_own_account(self):
        response = self.client.post(
            reverse("ADMIN:delete_user", args=[self.admin.pk]), follow=True
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertContains(response, "You cannot delete your own account.")
        self.assertTrue(User.objects.filter(pk=self.admin.pk).exists())

    def test_admin_cannot_delete_other_staff_accounts(self):
        other_admin = User.objects.create_user(
            username="admin2", password=PASSWORD, is_staff=True
        )
        response = self.client.post(
            reverse("ADMIN:delete_user", args=[other_admin.pk]), follow=True
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertContains(response, "Admin accounts cannot be removed here.")
        self.assertTrue(User.objects.filter(pk=other_admin.pk).exists())

    def test_admin_can_delete_hr_user_and_their_jobs(self):
        response = self.client.post(
            reverse("ADMIN:delete_user", args=[self.hr.pk]), follow=True
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertFalse(User.objects.filter(pk=self.hr.pk).exists())
        self.assertFalse(Job.objects.filter(pk=self.job.pk).exists())
        self.assertFalse(Application.objects.filter(pk=self.application.pk).exists())

    def test_admin_can_delete_job_and_its_applications(self):
        response = self.client.post(
            reverse("ADMIN:delete_job", args=[self.job.pk]), follow=True
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertContains(response, "was deleted")
        self.assertFalse(Job.objects.filter(pk=self.job.pk).exists())
        self.assertFalse(Application.objects.filter(pk=self.application.pk).exists())

    def test_admin_can_delete_application_and_apply_count_is_synced(self):
        response = self.client.post(
            reverse("ADMIN:delete_application", args=[self.application.pk]),
            follow=True,
        )
        self.assertRedirects(response, reverse("ADMIN:dashboard"))
        self.assertContains(response, "was deleted")
        self.assertFalse(Application.objects.filter(pk=self.application.pk).exists())
        self.job.refresh_from_db()
        self.assertEqual(self.job.apply_count, 0)

    def test_delete_endpoints_require_post(self):
        for url in (
            reverse("ADMIN:delete_user", args=[self.candidate.pk]),
            reverse("ADMIN:delete_job", args=[self.job.pk]),
            reverse("ADMIN:delete_application", args=[self.application.pk]),
        ):
            self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(User.objects.filter(pk=self.candidate.pk).exists())
        self.assertTrue(Job.objects.filter(pk=self.job.pk).exists())
        self.assertTrue(Application.objects.filter(pk=self.application.pk).exists())

    def test_non_admin_cannot_delete_anything(self):
        self.client.force_login(self.candidate)
        for url in (
            reverse("ADMIN:delete_user", args=[self.other_candidate.pk]),
            reverse("ADMIN:delete_job", args=[self.job.pk]),
            reverse("ADMIN:delete_application", args=[self.application.pk]),
        ):
            response = self.client.post(url, follow=True)
            self.assertRedirects(response, reverse("candidate:dashboard"))
        self.assertTrue(User.objects.filter(pk=self.other_candidate.pk).exists())
        self.assertTrue(Job.objects.filter(pk=self.job.pk).exists())
        self.assertTrue(Application.objects.filter(pk=self.application.pk).exists())
