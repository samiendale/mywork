import os
import shutil
import tempfile
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from Hr.models import HrProfile, Job

from .models import Application

PASSWORD = "BlueHorseRunning42!"
PDF_BYTES = b"%PDF-1.4\n% MyWork test resume\n%%EOF\n"


def resume_upload(name="resume.pdf", content=PDF_BYTES):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


def make_job(hr, title="Backend Developer", **overrides):
    data = {
        "hr": hr,
        "title": title,
        "company": "Acme Ltd",
        "location": "Remote",
        "salary_low": 30000,
        "salary_high": 50000,
        "deadline": timezone.localdate() + timedelta(days=10),
        "description": "Build and maintain web applications with Django.",
    }
    data.update(overrides)
    return Job.objects.create(**data)


class CandidateJobFeedTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.candidate = User.objects.create_user(username="cand1", password=PASSWORD)
        cls.other_candidate = User.objects.create_user(
            username="cand2", password=PASSWORD
        )
        cls.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr, company="Acme Ltd")
        cls.django_job = make_job(
            cls.hr,
            title="Junior Django Developer",
            company="Acme Ltd",
            location="Remote",
        )
        cls.design_job = make_job(
            cls.hr,
            title="Graphic Designer",
            company="Design Co",
            location="Addis Ababa",
            deadline=timezone.localdate() + timedelta(days=5),
        )
        cls.closed_job = make_job(
            cls.hr,
            title="Closed Role",
            deadline=timezone.localdate() - timedelta(days=1),
        )
        Application.objects.create(
            candidate=cls.candidate,
            job=cls.django_job,
            passing_year=2024,
            years_experience=1,
            resume="resumes/cand1.pdf",
        )

    def setUp(self):
        self.client.force_login(self.candidate)

    def test_feed_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("candidate:dashboard"))
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")

    def test_feed_lists_only_open_jobs(self):
        response = self.client.get(reverse("candidate:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Junior Django Developer")
        self.assertContains(response, "Graphic Designer")
        self.assertNotContains(response, "Closed Role")

    def test_feed_marks_jobs_the_candidate_applied_to(self):
        response = self.client.get(reverse("candidate:dashboard"))
        jobs = {job.pk: job for job in response.context["jobs"]}
        self.assertTrue(jobs[self.django_job.pk].applied)
        self.assertFalse(jobs[self.design_job.pk].applied)
        self.assertContains(response, "Applied")

    def test_search_by_title(self):
        response = self.client.get(reverse("candidate:dashboard"), {"q": "django"})
        self.assertContains(response, "Junior Django Developer")
        self.assertNotContains(response, "Graphic Designer")
        self.assertEqual(response.context["query"], "django")

    def test_search_by_company_and_location(self):
        response = self.client.get(reverse("candidate:dashboard"), {"q": "Design Co"})
        self.assertContains(response, "Graphic Designer")
        self.assertNotContains(response, "Junior Django Developer")
        response = self.client.get(reverse("candidate:dashboard"), {"q": "Addis"})
        self.assertContains(response, "Graphic Designer")
        self.assertNotContains(response, "Junior Django Developer")

    def test_search_with_no_matches_shows_empty_state(self):
        response = self.client.get(reverse("candidate:dashboard"), {"q": "astronaut"})
        self.assertContains(response, "No jobs match")
        self.assertNotContains(response, "Junior Django Developer")

    def test_feed_empty_state_when_no_open_jobs(self):
        Job.objects.update(deadline=timezone.localdate() - timedelta(days=1))
        response = self.client.get(reverse("candidate:dashboard"))
        self.assertContains(response, "There are no open jobs right now.")

    def test_non_candidate_is_redirected(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse("candidate:dashboard"), follow=True)
        self.assertRedirects(response, reverse("Hr:dashboard"))


class JobDetailTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.candidate = User.objects.create_user(username="cand1", password=PASSWORD)
        cls.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr, company="Acme Ltd")
        cls.job = make_job(cls.hr, title="Backend Developer")
        cls.closed_job = make_job(
            cls.hr,
            title="Closed Role",
            deadline=timezone.localdate() - timedelta(days=1),
        )
        cls.applied_job = make_job(cls.hr, title="Applied Role")
        Application.objects.create(
            candidate=cls.candidate,
            job=cls.applied_job,
            passing_year=2024,
            years_experience=1,
            resume="resumes/cand1.pdf",
        )

    def setUp(self):
        self.client.force_login(self.candidate)

    def test_job_detail_shows_information_and_apply_button(self):
        response = self.client.get(
            reverse("candidate:job_detail", args=[self.job.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Backend Developer")
        self.assertContains(response, "Acme Ltd")
        self.assertContains(
            response, "Build and maintain web applications with Django."
        )
        self.assertContains(
            response, f'href="{reverse("candidate:apply", args=[self.job.pk])}"'
        )
        self.assertContains(response, "Apply now")

    def test_job_detail_shows_application_status_instead_of_apply_button(self):
        response = self.client.get(
            reverse("candidate:job_detail", args=[self.applied_job.pk])
        )
        self.assertContains(response, "Pending")
        self.assertContains(response, "View all my applications")
        self.assertNotContains(
            response, reverse("candidate:apply", args=[self.applied_job.pk])
        )

    def test_closed_job_detail_hides_apply_button(self):
        response = self.client.get(
            reverse("candidate:job_detail", args=[self.closed_job.pk])
        )
        self.assertContains(response, "Applications for this job are closed.")
        self.assertNotContains(
            response, reverse("candidate:apply", args=[self.closed_job.pk])
        )

    def test_missing_job_returns_404(self):
        response = self.client.get(
            reverse("candidate:job_detail", args=[999999])
        )
        self.assertEqual(response.status_code, 404)

    def test_non_candidate_cannot_view_job_detail(self):
        self.client.force_login(self.hr)
        response = self.client.get(
            reverse("candidate:job_detail", args=[self.job.pk]), follow=True
        )
        self.assertRedirects(response, reverse("Hr:dashboard"))


class ApplyTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_root = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.media_root)
        cls.media_override.enable()
        cls.addClassCleanup(shutil.rmtree, cls.media_root, True)
        cls.addClassCleanup(cls.media_override.disable)

    @classmethod
    def setUpTestData(cls):
        cls.candidate = User.objects.create_user(username="cand1", password=PASSWORD)
        cls.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr, company="Acme Ltd")
        cls.job = make_job(cls.hr, title="Backend Developer")
        cls.closed_job = make_job(
            cls.hr,
            title="Closed Role",
            deadline=timezone.localdate() - timedelta(days=1),
        )

    def setUp(self):
        self.client.force_login(self.candidate)

    def application_data(self, **overrides):
        data = {
            "passing_year": timezone.localdate().year - 1,
            "years_experience": 2,
            "resume": resume_upload(),
        }
        data.update(overrides)
        return data

    def test_apply_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("candidate:apply", args=[self.job.pk]))
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")

    def test_apply_page_shows_form(self):
        response = self.client.get(reverse("candidate:apply", args=[self.job.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Backend Developer")
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, 'id="id_resume"')

    def test_candidate_can_apply_and_apply_count_increases(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]), self.application_data()
        )
        self.assertRedirects(
            response, reverse("candidate:job_detail", args=[self.job.pk])
        )
        application = Application.objects.get(candidate=self.candidate, job=self.job)
        self.assertEqual(application.passing_year, timezone.localdate().year - 1)
        self.assertEqual(application.years_experience, 2)
        self.assertEqual(application.status, Application.STATUS_PENDING)
        self.assertTrue(application.resume.name.endswith(".pdf"))
        self.assertTrue(os.path.exists(application.resume.path))
        self.job.refresh_from_db()
        self.assertEqual(self.job.apply_count, 1)

    def test_docx_resume_is_accepted(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(
                resume=resume_upload("resume.docx", b"PK\x03\x04 fake docx")
            ),
        )
        self.assertRedirects(
            response, reverse("candidate:job_detail", args=[self.job.pk])
        )
        self.assertTrue(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_apply_to_closed_job_is_blocked(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.closed_job.pk]),
            self.application_data(),
            follow=True,
        )
        self.assertContains(response, "Applications for this job are closed.")
        self.assertFalse(
            Application.objects.filter(
                candidate=self.candidate, job=self.closed_job
            ).exists()
        )

    def test_duplicate_application_is_blocked(self):
        Application.objects.create(
            candidate=self.candidate,
            job=self.job,
            passing_year=2024,
            years_experience=1,
            resume="resumes/existing.pdf",
        )
        Job.objects.filter(pk=self.job.pk).update(apply_count=1)
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(),
            follow=True,
        )
        self.assertContains(response, "You have already applied for this job.")
        self.assertEqual(
            Application.objects.filter(candidate=self.candidate, job=self.job).count(),
            1,
        )
        self.job.refresh_from_db()
        self.assertEqual(self.job.apply_count, 1)

    def test_invalid_resume_extension_is_rejected(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(resume=resume_upload("resume.txt", b"plain text")),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Resume must be a PDF, DOC or DOCX file.")
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )
        self.job.refresh_from_db()
        self.assertEqual(self.job.apply_count, 0)

    def test_oversized_resume_is_rejected(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(
                resume=resume_upload("big.pdf", b"x" * (5 * 1024 * 1024 + 1))
            ),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Resume must be 5 MB or smaller.")
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_empty_resume_is_rejected(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(resume=resume_upload("empty.pdf", b"")),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The submitted file is empty.")
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_passing_year_out_of_range_is_rejected(self):
        current_year = timezone.localdate().year
        for year in (1949, current_year + 1):
            response = self.client.post(
                reverse("candidate:apply", args=[self.job.pk]),
                self.application_data(passing_year=year),
            )
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, "Passing year must be between 1950 and")
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_excessive_experience_is_rejected(self):
        response = self.client.post(
            reverse("candidate:apply", args=[self.job.pk]),
            self.application_data(years_experience=51),
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Years of experience must be 50 or less.")
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_required_fields_are_enforced(self):
        response = self.client.post(reverse("candidate:apply", args=[self.job.pk]), {})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            Application.objects.filter(candidate=self.candidate, job=self.job).exists()
        )

    def test_non_candidate_cannot_apply(self):
        self.client.force_login(self.hr)
        response = self.client.get(
            reverse("candidate:apply", args=[self.job.pk]), follow=True
        )
        self.assertRedirects(response, reverse("Hr:dashboard"))


class MyApplicationsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.candidate = User.objects.create_user(username="cand1", password=PASSWORD)
        cls.other_candidate = User.objects.create_user(
            username="cand2", password=PASSWORD
        )
        cls.hr = User.objects.create_user(username="hr1", password=PASSWORD)
        HrProfile.objects.create(user=cls.hr, company="Acme Ltd")
        cls.jobs = [make_job(cls.hr, title=f"Role {index}") for index in range(1, 5)]
        Application.objects.create(
            candidate=cls.candidate,
            job=cls.jobs[0],
            passing_year=2024,
            years_experience=1,
            resume="resumes/a.pdf",
            status=Application.STATUS_PENDING,
        )
        Application.objects.create(
            candidate=cls.candidate,
            job=cls.jobs[1],
            passing_year=2024,
            years_experience=1,
            resume="resumes/b.pdf",
            status=Application.STATUS_SELECTED,
        )
        Application.objects.create(
            candidate=cls.candidate,
            job=cls.jobs[2],
            passing_year=2024,
            years_experience=1,
            resume="resumes/c.pdf",
            status=Application.STATUS_REJECTED,
        )
        Application.objects.create(
            candidate=cls.other_candidate,
            job=cls.jobs[3],
            passing_year=2024,
            years_experience=1,
            resume="resumes/d.pdf",
            status=Application.STATUS_PENDING,
        )

    def setUp(self):
        self.client.force_login(self.candidate)

    def test_my_applications_lists_only_own_applications_with_status(self):
        response = self.client.get(reverse("candidate:my_applications"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Role 1")
        self.assertContains(response, "Role 2")
        self.assertContains(response, "Role 3")
        self.assertNotContains(response, "Role 4")
        self.assertContains(response, "Pending")
        self.assertContains(response, "Selected")
        self.assertContains(response, "Rejected")
        self.assertContains(response, "badge-pending")
        self.assertContains(response, "badge-selected")
        self.assertContains(response, "badge-rejected")
        self.assertEqual(
            response.context["summary"],
            {"total": 3, "pending": 1, "selected": 1, "rejected": 1},
        )
        self.assertEqual(response.context["applications"].count(), 3)

    def test_empty_state_when_candidate_has_no_applications(self):
        self.client.force_login(self.other_candidate)
        Application.objects.filter(candidate=self.other_candidate).delete()
        response = self.client.get(reverse("candidate:my_applications"))
        self.assertContains(response, "You have not applied for any jobs yet.")
        self.assertNotContains(response, "Role 4")

    def test_my_applications_requires_login(self):
        self.client.logout()
        response = self.client.get(reverse("candidate:my_applications"))
        self.assertRedirects(response, reverse("authuser:landing") + "?login=1")

    def test_non_candidate_is_redirected(self):
        self.client.force_login(self.hr)
        response = self.client.get(reverse("candidate:my_applications"), follow=True)
        self.assertRedirects(response, reverse("Hr:dashboard"))
