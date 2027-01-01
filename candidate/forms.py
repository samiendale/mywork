import os

from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Application

ALLOWED_RESUME_EXTENSIONS = (".pdf", ".doc", ".docx")
MAX_RESUME_SIZE = 5 * 1024 * 1024
MIN_PASSING_YEAR = 1950
MAX_YEARS_EXPERIENCE = 50


def validate_resume_file(resume):
    extension = os.path.splitext(resume.name)[1].lower()
    if extension not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError("Resume must be a PDF, DOC or DOCX file.")
    if resume.size > MAX_RESUME_SIZE:
        raise ValidationError("Resume must be 5 MB or smaller.")
    if resume.size == 0:
        raise ValidationError("The uploaded resume file is empty.")


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["passing_year", "years_experience", "resume"]
        widgets = {
            "passing_year": forms.NumberInput(attrs={"min": MIN_PASSING_YEAR}),
            "years_experience": forms.NumberInput(
                attrs={"min": 0, "max": MAX_YEARS_EXPERIENCE}
            ),
            "resume": forms.ClearableFileInput(
                attrs={"accept": ".pdf,.doc,.docx"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        current_year = timezone.localdate().year
        self.fields["passing_year"].widget.attrs["max"] = current_year
        self.fields["passing_year"].help_text = (
            f"Year you completed your studies (1950–{current_year})."
        )
        self.fields["years_experience"].help_text = (
            "Enter 0 if you have no work experience."
        )
        self.fields["resume"].help_text = "PDF, DOC or DOCX file, up to 5 MB."

    def clean_passing_year(self):
        passing_year = self.cleaned_data["passing_year"]
        current_year = timezone.localdate().year
        if passing_year < MIN_PASSING_YEAR or passing_year > current_year:
            raise ValidationError(
                f"Passing year must be between {MIN_PASSING_YEAR} and {current_year}."
            )
        return passing_year

    def clean_years_experience(self):
        years_experience = self.cleaned_data["years_experience"]
        if years_experience > MAX_YEARS_EXPERIENCE:
            raise ValidationError(
                f"Years of experience must be {MAX_YEARS_EXPERIENCE} or less."
            )
        return years_experience

    def clean_resume(self):
        resume = self.cleaned_data["resume"]
        validate_resume_file(resume)
        return resume
