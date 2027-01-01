from django import forms
from django.contrib.auth import get_user_model

from .models import Doctor, DoctorSchedule


User = get_user_model()


class DoctorRegistrationForm(forms.ModelForm):

    user = forms.ModelChoiceField(
        queryset=User.objects.filter(
            role=User.Role.DOCTOR,
            doctor_profile__isnull=True,
        ),
        empty_label="Select Doctor",
        widget=forms.Select(
            attrs={"class": "form-select"}
        ),
        label="Doctor Account",
    )

    class Meta:
        model = Doctor
        fields = [
            "user",
            "specialization",
            "qualification",
            "experience_years",
            "consultation_fee",
            "phone",
            "bio",
        ]

        widgets = {
            "specialization": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Cardiologist",
                }
            ),
            "qualification": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. MBBS, FCPS",
                }
            ),
            "experience_years": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                }
            ),
            "consultation_fee": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "step": "0.01",
                    "min": 0,
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter phone number",
                }
            ),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Enter professional introduction",
                }
            ),
        }


class DoctorScheduleForm(forms.ModelForm):

    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.select_related("user").all(),
        empty_label="Select Doctor",
        widget=forms.Select(
            attrs={"class": "form-select"}
        ),
        label="Doctor",
    )

    class Meta:
        model = DoctorSchedule
        fields = [
            "doctor",
            "day_of_week",
            "start_time",
            "end_time",
            "is_available",
        ]

        widgets = {
            "day_of_week": forms.Select(
                attrs={"class": "form-select"}
            ),
            "start_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
            "end_time": forms.TimeInput(
                attrs={
                    "class": "form-control",
                    "type": "time",
                }
            ),
            "is_available": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if start_time and end_time and start_time >= end_time:
            self.add_error(
                "end_time",
                "End time must be later than start time.",
            )

        return cleaned_data
