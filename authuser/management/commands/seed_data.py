from datetime import timedelta

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from candidate.models import Application
from Hr.models import HrProfile, Job

DUMMY_PDF = b"%PDF-1.4\n% MyWork placeholder resume for seed data\n%%EOF\n"

ADMIN_PASSWORD = "Admin@12345"
HR_PASSWORD = "Hr@12345"
CANDIDATE_PASSWORD = "Cand@12345"


class Command(BaseCommand):
    help = "Create demo accounts, job posts and applications for local development."

    def make_user(self, username, email, password, **extra):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, **extra},
        )
        if created:
            user.set_password(password)
            user.save()
        return user

    @transaction.atomic
    def handle(self, *args, **options):
        today = timezone.localdate()

        self.make_user(
            "admin",
            "admin@mywork.test",
            ADMIN_PASSWORD,
            is_staff=True,
            is_superuser=True,
        )
        hr1 = self.make_user("hr1", "hr1@mywork.test", HR_PASSWORD)
        hr2 = self.make_user("hr2", "hr2@mywork.test", HR_PASSWORD)
        HrProfile.objects.get_or_create(
            user=hr1,
            defaults={
                "company": "Tech Solutions Ltd",
                "website": "https://techsolutions.example.com",
            },
        )
        HrProfile.objects.get_or_create(
            user=hr2,
            defaults={
                "company": "Bright Design Studio",
                "website": "https://brightdesign.example.com",
            },
        )

        candidates = {
            "candidate1": self.make_user(
                "candidate1", "candidate1@mywork.test", CANDIDATE_PASSWORD
            ),
            "candidate2": self.make_user(
                "candidate2", "candidate2@mywork.test", CANDIDATE_PASSWORD
            ),
            "candidate3": self.make_user(
                "candidate3", "candidate3@mywork.test", CANDIDATE_PASSWORD
            ),
        }

        jobs = [
            {
                "hr": hr1,
                "title": "Junior Django Developer",
                "company": "Tech Solutions Ltd",
                "location": "Addis Ababa",
                "salary_low": 25000,
                "salary_high": 40000,
                "deadline": today + timedelta(days=21),
                "description": (
                    "Build and maintain Django web applications.\n"
                    "Work with templates, models and forms.\n"
                    "Good understanding of HTML, CSS and JavaScript is required."
                ),
            },
            {
                "hr": hr1,
                "title": "Database Administrator",
                "company": "Tech Solutions Ltd",
                "location": "Addis Ababa",
                "salary_low": 30000,
                "salary_high": 50000,
                "deadline": today + timedelta(days=14),
                "description": (
                    "Manage and tune SQL databases.\n"
                    "Monitor backups and performance.\n"
                    "Experience with SQL and Linux is an advantage."
                ),
            },
            {
                "hr": hr2,
                "title": "Frontend Developer (React)",
                "company": "Bright Design Studio",
                "location": "Remote",
                "salary_low": 28000,
                "salary_high": 45000,
                "deadline": today + timedelta(days=30),
                "description": (
                    "Build responsive user interfaces with React.\n"
                    "Work closely with designers and back-end developers.\n"
                    "Strong HTML, CSS and JavaScript skills required."
                ),
            },
            {
                "hr": hr2,
                "title": "Graphic Designer",
                "company": "Bright Design Studio",
                "location": "Bahir Dar",
                "salary_low": 18000,
                "salary_high": 30000,
                "deadline": today + timedelta(days=10),
                "description": (
                    "Design posters, social media visuals and brand assets.\n"
                    "Prepare files for print and web.\n"
                    "A portfolio is required."
                ),
            },
            {
                "hr": hr1,
                "title": "Backend Engineer (Python)",
                "company": "Tech Solutions Ltd",
                "location": "Remote",
                "salary_low": 45000,
                "salary_high": 70000,
                "deadline": today + timedelta(days=45),
                "description": (
                    "Design APIs and background jobs in Python.\n"
                    "Write tests and review code.\n"
                    "Experience with Django and REST APIs is required."
                ),
            },
        ]

        jobs_by_title = {}
        for data in jobs:
            lookup = {"hr": data["hr"], "title": data["title"]}
            defaults = {
                key: value for key, value in data.items() if key not in lookup
            }
            job, _ = Job.objects.get_or_create(**lookup, defaults=defaults)
            jobs_by_title[job.title] = job

        applications = [
            ("candidate1", "Junior Django Developer", 2024, 1, "pending"),
            ("candidate2", "Junior Django Developer", 2022, 3, "selected"),
            ("candidate2", "Database Administrator", 2022, 3, "pending"),
            ("candidate3", "Frontend Developer (React)", 2025, 0, "pending"),
            ("candidate1", "Frontend Developer (React)", 2024, 1, "rejected"),
        ]

        for username, title, passing_year, years_experience, status in applications:
            job = jobs_by_title[title]
            application, created = Application.objects.get_or_create(
                candidate=candidates[username],
                job=job,
                defaults={
                    "passing_year": passing_year,
                    "years_experience": years_experience,
                    "status": status,
                },
            )
            if created:
                application.resume.save(
                    f"{username}_{job.pk}.pdf",
                    ContentFile(DUMMY_PDF),
                    save=True,
                )

        for job in Job.objects.all():
            count = job.applications.count()
            if job.apply_count != count:
                job.apply_count = count
                job.save(update_fields=["apply_count"])

        if options["verbosity"] >= 1:
            self.stdout.write(self.style.SUCCESS("Seed data is ready."))
            self.stdout.write("Demo accounts:")
            self.stdout.write(f"  Admin:     admin / {ADMIN_PASSWORD}")
            self.stdout.write(f"  HR:        hr1, hr2 / {HR_PASSWORD}")
            self.stdout.write(
                f"  Candidate: candidate1, candidate2, candidate3 / {CANDIDATE_PASSWORD}"
            )
