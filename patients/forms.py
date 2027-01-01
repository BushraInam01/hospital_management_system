from django import forms
from django.contrib.auth import get_user_model

from .models import MedicalHistory, Patient


User = get_user_model()


class PatientRegistrationForm(forms.Form):

    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter first name",
        }),
    )

    last_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter last name",
        }),
    )

    father_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter father's name",
        }),
    )

    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={
            "class": "form-control",
            "type": "date",
        }),
    )

    gender = forms.ChoiceField(
        choices=Patient.Gender.choices,
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    blood_group = forms.ChoiceField(
        choices=[
            ("", "Select blood group"),
            *Patient.BloodGroup.choices,
        ],
        required=False,
        widget=forms.Select(attrs={
            "class": "form-select",
        }),
    )

    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Enter phone number",
        }),
    )

    address = forms.CharField(
        widget=forms.Textarea(attrs={
            "class": "form-control",
            "rows": 3,
            "placeholder": "Enter complete address",
        }),
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            "class": "form-control",
            "placeholder": "Enter email address",
        }),
    )

    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "placeholder": "Create password",
            "autocomplete": "new-password",
        }),
        strip=False,
    )

    def clean_email(self):
        email = self.cleaned_data["email"].strip()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email


class MedicalHistoryForm(forms.ModelForm):

    class Meta:
        model = MedicalHistory
        fields = [
            "condition",
            "description",
            "diagnosed_on",
        ]

        widgets = {
            "condition": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter medical condition",
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter medical history details",
            }),
            "diagnosed_on": forms.DateInput(attrs={
                "class": "form-control",
                "type": "date",
            }),
        }
