from django.conf import settings
from django.db import models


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
