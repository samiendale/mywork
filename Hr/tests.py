import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from candidate.models import Application
from Hr.models import HrProfile, Job

PASSWORD = "BlueHorseRunning42!"


class HRJobCRUDTests(TestCase):
    def setUp(self):
        self.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=self.hr, company="Acme Ltd")
        self.other_hr = User.objects.create_user(username="hr2", password=PASSWORD)
        HrProfile.objects.create(user=self.other_hr, company="Other Co")
        self.candidate = User.objects.create_user(username="cand1", password=PASSWORD)
        self.client.login(username="hr1", password=PASSWORD)

    def job_data(self, **overrides):
        data = {
            "title": "Backend Developer",
            "company": "Acme Ltd",
            "location": "Remote",
            "salary_low": 30000,
            "salary_high": 50000,
            "deadline": (timezone.localdate() + timedelta(days=10)).isoformat(),
            "description": "Build and maintain web applications with Django.",
        }
        data.update(overrides)
        return data

    def make_job(self, hr, title="Backend Developer"):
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

    def test_dashboard_lists_only_own_jobs(self):
        self.make_job(self.hr, title="My own job")
        self.make_job(self.other_hr, title="Someone elses job")
        response = self.client.get(reverse("Hr:dashboard"))
        self.assertContains(response, "My own job")
        self.assertNotContains(response, "Someone elses job")

    def test_hr_can_create_job(self):
        response = self.client.post(reverse("Hr:job_create"), self.job_data())
        self.assertRedirects(response, reverse("Hr:dashboard"))
        job = Job.objects.get(title="Backend Developer")
        self.assertEqual(job.hr, self.hr)
        self.assertTrue(job.is_open)
        self.assertEqual(job.apply_count, 0)

    def test_job_create_rejects_past_deadline(self):
        data = self.job_data(
            deadline=(timezone.localdate() - timedelta(days=1)).isoformat()
        )
        response = self.client.post(reverse("Hr:job_create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Job.objects.exists())

    def test_job_create_rejects_salary_high_below_salary_low(self):
        data = self.job_data(salary_low=50000, salary_high=30000)
        response = self.client.post(reverse("Hr:job_create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Job.objects.exists())

    def test_job_create_requires_fields(self):
        response = self.client.post(reverse("Hr:job_create"), {})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Job.objects.exists())

    def test_create_form_prefills_company(self):
        response = self.client.get(reverse("Hr:job_create"))
        self.assertContains(response, 'value="Acme Ltd"')

    def test_hr_can_edit_own_job(self):
        job = self.make_job(self.hr, title="Old title")
        response = self.client.post(
            reverse("Hr:job_edit", args=[job.pk]),
            self.job_data(title="Updated title"),
        )
        self.assertRedirects(response, reverse("Hr:dashboard"))
        job.refresh_from_db()
        self.assertEqual(job.title, "Updated title")
        self.assertEqual(job.company, "Acme Ltd")
        self.assertEqual(job.salary_high, 50000)

    def test_hr_can_delete_own_job(self):
        job = self.make_job(self.hr)
        response = self.client.post(reverse("Hr:job_delete", args=[job.pk]))
        self.assertRedirects(response, reverse("Hr:dashboard"))
        self.assertFalse(Job.objects.filter(pk=job.pk).exists())

    def test_delete_requires_post(self):
        job = self.make_job(self.hr)
        response = self.client.get(reverse("Hr:job_delete", args=[job.pk]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Job.objects.filter(pk=job.pk).exists())

    def test_hr_cannot_edit_or_delete_another_hrs_job(self):
        job = self.make_job(self.other_hr)
        self.assertEqual(
            self.client.get(reverse("Hr:job_edit", args=[job.pk])).status_code, 404
        )
        self.assertEqual(
            self.client.post(
                reverse("Hr:job_edit", args=[job.pk]), self.job_data()
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("Hr:job_delete", args=[job.pk])).status_code, 404
        )
        self.assertTrue(Job.objects.filter(pk=job.pk).exists())

    def test_candidate_cannot_access_hr_views(self):
        self.client.logout()
        self.client.login(username="cand1", password=PASSWORD)
        response = self.client.get(reverse("Hr:job_create"), follow=True)
        self.assertRedirects(response, reverse("candidate:dashboard"))

    def test_application_is_deleted_with_job(self):
        job = self.make_job(self.hr)
        Application.objects.create(
            candidate=self.candidate,
            job=job,
            passing_year=2024,
            years_experience=1,
            resume="resumes/test.pdf",
        )
        self.client.post(reverse("Hr:job_delete", args=[job.pk]))
        self.assertFalse(Application.objects.filter(job_id=job.pk).exists())


class SeedDataTests(TestCase):
    def test_seed_data_is_idempotent(self):
        media_root = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=media_root):
                call_command("seed_data", verbosity=0)
                user_count = User.objects.count()
                job_count = Job.objects.count()
                application_count = Application.objects.count()
                call_command("seed_data", verbosity=0)
        finally:
            shutil.rmtree(media_root, ignore_errors=True)

        self.assertEqual(User.objects.count(), user_count)
        self.assertEqual(Job.objects.count(), job_count)
        self.assertEqual(Application.objects.count(), application_count)
        self.assertTrue(
            User.objects.filter(username="admin", is_staff=True).exists()
        )
        for job in Job.objects.all():
            self.assertEqual(job.apply_count, job.applications.count())
