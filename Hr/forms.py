from django import forms
from django.utils import timezone

from .models import Job


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "title",
            "company",
            "location",
            "salary_low",
            "salary_high",
            "deadline",
            "description",
        ]
        widgets = {
            "deadline": forms.DateInput(attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 5}),
            "salary_low": forms.NumberInput(attrs={"min": 0}),
            "salary_high": forms.NumberInput(attrs={"min": 0}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["deadline"].widget.attrs["min"] = timezone.localdate().isoformat()

    def clean_deadline(self):
        deadline = self.cleaned_data["deadline"]
        if deadline <= timezone.localdate():
            raise forms.ValidationError("Deadline must be a future date.")
        return deadline

    def clean(self):
        cleaned_data = super().clean()
        salary_low = cleaned_data.get("salary_low")
        salary_high = cleaned_data.get("salary_high")
        if (
            salary_low is not None
            and salary_high is not None
            and salary_high < salary_low
        ):
            self.add_error(
                "salary_high",
                "Maximum salary must be greater than or equal to minimum salary.",
            )
        return cleaned_data
