from django.conf import settings
from django.db import models


class Application(models.Model):
    STATUS_PENDING = "pending"
    STATUS_SELECTED = "selected"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_SELECTED, "Selected"),
        (STATUS_REJECTED, "Rejected"),
    ]

    candidate = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="applications",
    )
    job = models.ForeignKey(
        "Hr.Job",
        on_delete=models.CASCADE,
        related_name="applications",
    )
    passing_year = models.PositiveIntegerField()
    years_experience = models.PositiveIntegerField(default=0)
    resume = models.FileField(upload_to="resumes/")
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-applied_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["candidate", "job"],
                name="unique_application_per_candidate_job",
            ),
        ]

    def __str__(self):
        return f"{self.candidate.username} -> {self.job.title} ({self.status})"
