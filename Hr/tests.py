import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from candidate.models import Application
from Hr.models import HrProfile, Job

PASSWORD = "BlueHorseRunning42!"
PDF_BYTES = b"%PDF-1.4\n% MyWork test resume\n%%EOF\n"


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


class ApplicantManagementTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.media_root = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.media_root)
        cls.media_override.enable()
        try:
            super().setUpClass()
        except Exception:
            cls.media_override.disable()
            shutil.rmtree(cls.media_root, ignore_errors=True)
            raise
        cls.addClassCleanup(shutil.rmtree, cls.media_root, True)
        cls.addClassCleanup(cls.media_override.disable)

    @classmethod
    def setUpTestData(cls):
        cls.hr1 = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr1, company="Acme Ltd")
        cls.hr2 = User.objects.create_user(username="hr2", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr2, company="Other Co")
        cls.candidate1 = User.objects.create_user(
            username="cand1", email="cand1@example.com", password=PASSWORD
        )
        cls.candidate2 = User.objects.create_user(
            username="cand2", email="cand2@example.com", password=PASSWORD
        )
        cls.job1 = Job.objects.create(
            hr=cls.hr1,
            title="Backend Developer",
            company="Acme Ltd",
            location="Remote",
            salary_low=30000,
            salary_high=50000,
            deadline=timezone.localdate() + timedelta(days=10),
            description="Build and maintain web applications with Django.",
        )
        cls.job2 = Job.objects.create(
            hr=cls.hr2,
            title="Designer",
            company="Other Co",
            location="Addis Ababa",
            salary_low=20000,
            salary_high=35000,
            deadline=timezone.localdate() + timedelta(days=10),
            description="Design things.",
        )
        cls.application1 = Application.objects.create(
            candidate=cls.candidate1,
            job=cls.job1,
            passing_year=2024,
            years_experience=2,
            resume=SimpleUploadedFile(
                "candidate1_resume.pdf", PDF_BYTES, content_type="application/pdf"
            ),
            status=Application.STATUS_PENDING,
        )
        cls.application2 = Application.objects.create(
            candidate=cls.candidate2,
            job=cls.job1,
            passing_year=2021,
            years_experience=5,
            resume="resumes/candidate2_resume.pdf",
            status=Application.STATUS_SELECTED,
        )
        cls.other_application = Application.objects.create(
            candidate=cls.candidate1,
            job=cls.job2,
            passing_year=2024,
            years_experience=2,
            resume="resumes/candidate1_other.pdf",
            status=Application.STATUS_PENDING,
        )

    def setUp(self):
        self.client.force_login(self.hr1)

    def test_hr_sees_applicants_for_own_job(self):
        response = self.client.get(reverse("Hr:job_applicants", args=[self.job1.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Backend Developer")
        self.assertContains(response, "cand1")
        self.assertContains(response, "cand2")
        self.assertContains(response, "Download resume")
        self.assertContains(response, "Select")
        self.assertContains(response, "Remove")
        self.assertEqual(
            response.context["summary"],
            {"total": 2, "pending": 1, "selected": 1, "rejected": 0},
        )
        application_ids = {
            application.pk for application in response.context["applications"]
        }
        self.assertEqual(
            application_ids, {self.application1.pk, self.application2.pk}
        )

    def test_applicants_page_shows_empty_state(self):
        empty_job = Job.objects.create(
            hr=self.hr1,
            title="Empty Role",
            company="Acme Ltd",
            location="Remote",
            salary_low=1000,
            salary_high=2000,
            deadline=timezone.localdate() + timedelta(days=3),
            description="No applicants yet.",
        )
        response = self.client.get(
            reverse("Hr:job_applicants", args=[empty_job.pk])
        )
        self.assertContains(response, "No applications for this job yet.")

    def test_hr_cannot_view_another_hrs_applicants(self):
        response = self.client.get(reverse("Hr:job_applicants", args=[self.job2.pk]))
        self.assertEqual(response.status_code, 404)

    def test_hr_can_download_resume_for_own_job(self):
        response = self.client.get(
            reverse("Hr:download_resume", args=[self.application1.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn("candidate1_resume.pdf", response["Content-Disposition"])
        self.assertEqual(b"".join(response.streaming_content), PDF_BYTES)

    def test_hr_cannot_download_resume_for_another_hrs_job(self):
        response = self.client.get(
            reverse("Hr:download_resume", args=[self.other_application.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_download_missing_resume_file_redirects_with_error(self):
        extra_job = Job.objects.create(
            hr=self.hr1,
            title="Missing Resume Role",
            company="Acme Ltd",
            location="Remote",
            salary_low=10000,
            salary_high=20000,
            deadline=timezone.localdate() + timedelta(days=5),
            description="Testing missing resume files.",
        )
        broken = Application.objects.create(
            candidate=self.candidate1,
            job=extra_job,
            passing_year=2020,
            years_experience=3,
            resume="resumes/missing.pdf",
        )
        response = self.client.get(
            reverse("Hr:download_resume", args=[broken.pk]), follow=True
        )
        self.assertRedirects(
            response, reverse("Hr:job_applicants", args=[extra_job.pk])
        )
        self.assertContains(response, "The resume file could not be found on the server.")

    def test_candidate_cannot_download_resume(self):
        self.client.force_login(self.candidate1)
        response = self.client.get(
            reverse("Hr:download_resume", args=[self.application1.pk]), follow=True
        )
        self.assertRedirects(response, reverse("candidate:dashboard"))

    def test_hr_can_select_applicant(self):
        response = self.client.post(
            reverse("Hr:update_application_status", args=[self.application1.pk]),
            {"status": Application.STATUS_SELECTED},
            follow=True,
        )
        self.assertRedirects(
            response, reverse("Hr:job_applicants", args=[self.job1.pk])
        )
        self.assertContains(response, "was selected")
        self.application1.refresh_from_db()
        self.assertEqual(self.application1.status, Application.STATUS_SELECTED)

    def test_hr_can_remove_applicant(self):
        response = self.client.post(
            reverse("Hr:update_application_status", args=[self.application1.pk]),
            {"status": Application.STATUS_REJECTED},
            follow=True,
        )
        self.assertRedirects(
            response, reverse("Hr:job_applicants", args=[self.job1.pk])
        )
        self.assertContains(response, "was removed")
        self.application1.refresh_from_db()
        self.assertEqual(self.application1.status, Application.STATUS_REJECTED)

    def test_invalid_status_is_ignored(self):
        response = self.client.post(
            reverse("Hr:update_application_status", args=[self.application1.pk]),
            {"status": "bogus"},
            follow=True,
        )
        self.assertRedirects(
            response, reverse("Hr:job_applicants", args=[self.job1.pk])
        )
        self.assertContains(response, "not valid")
        self.application1.refresh_from_db()
        self.assertEqual(self.application1.status, Application.STATUS_PENDING)

    def test_status_update_requires_post(self):
        response = self.client.get(
            reverse("Hr:update_application_status", args=[self.application1.pk])
        )
        self.assertEqual(response.status_code, 405)
        self.application1.refresh_from_db()
        self.assertEqual(self.application1.status, Application.STATUS_PENDING)

    def test_hr_cannot_update_status_for_another_hrs_job(self):
        response = self.client.post(
            reverse("Hr:update_application_status", args=[self.other_application.pk]),
            {"status": Application.STATUS_SELECTED},
        )
        self.assertEqual(response.status_code, 404)
        self.other_application.refresh_from_db()
        self.assertEqual(self.other_application.status, Application.STATUS_PENDING)

    def test_candidate_cannot_update_status(self):
        self.client.force_login(self.candidate1)
        response = self.client.post(
            reverse("Hr:update_application_status", args=[self.application1.pk]),
            {"status": Application.STATUS_SELECTED},
            follow=True,
        )
        self.assertRedirects(response, reverse("candidate:dashboard"))
        self.application1.refresh_from_db()
        self.assertEqual(self.application1.status, Application.STATUS_PENDING)
