from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class HrProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="hrprofile",
    )
    company = models.CharField(max_length=150)
    website = models.URLField(blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.company})"


class Job(models.Model):
    hr = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="jobs",
    )
    title = models.CharField(max_length=150)
    company = models.CharField(max_length=150)
    location = models.CharField(max_length=150)
    salary_low = models.PositiveIntegerField()
    salary_high = models.PositiveIntegerField()
    deadline = models.DateField()
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    apply_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(salary_high__gte=F("salary_low")),
                name="job_salary_high_gte_low",
            ),
        ]

    def __str__(self):
        return f"{self.title} at {self.company}"

    @property
    def is_open(self):
        return self.deadline >= timezone.localdate()

    def sync_apply_count(self):
        count = self.applications.count()
        if self.apply_count != count:
            self.apply_count = count
            self.save(update_fields=["apply_count"])
