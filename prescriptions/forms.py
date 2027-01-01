from django import forms
from django.forms import inlineformset_factory

from .models import LabReport, Prescription, PrescriptionItem


class PrescriptionForm(forms.ModelForm):
    class Meta:
        model = Prescription
        fields = ["patient", "notes"]
        widgets = {
            "patient": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }


class PrescriptionItemForm(forms.ModelForm):
    class Meta:
        model = PrescriptionItem
        fields = [
            "medicine_name",
            "dosage",
            "frequency",
            "duration",
            "instructions",
        ]
        widgets = {
            "medicine_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "dosage": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "frequency": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "duration": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "instructions": forms.Textarea(
                attrs={"class": "form-control", "rows": 2}
            ),
        }


PrescriptionItemFormSet = inlineformset_factory(
    Prescription,
    PrescriptionItem,
    form=PrescriptionItemForm,
    extra=2,
    min_num=1,
    validate_min=True,
    can_delete=False,
)


class LabReportRequestForm(forms.ModelForm):
    class Meta:
        model = LabReport
        fields = ["patient", "test_name", "description"]
        widgets = {
            "patient": forms.Select(attrs={"class": "form-select"}),
            "test_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }


class LabReportUpdateForm(forms.ModelForm):
    class Meta:
        model = LabReport
        fields = ["result", "report_file", "status"]
        widgets = {
            "result": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
            "report_file": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
            "status": forms.Select(attrs={"class": "form-select"}),
        }
