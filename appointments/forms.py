from django import forms

from doctors.models import Doctor
from patients.models import Patient

from .models import Appointment


class AppointmentBookingForm(forms.ModelForm):

    class Meta:
        model = Appointment

        fields = [
            "patient",
            "doctor",
            "appointment_date",
            "start_time",
            "end_time",
            "reason",
        ]

        widgets = {
            "patient": forms.Select(
                attrs={"class": "form-select"}
            ),
            "doctor": forms.Select(
                attrs={"class": "form-select"}
            ),
            "appointment_date": forms.DateInput(
                attrs={
                    "class": "form-control",
                    "type": "date",
                }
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
            "reason": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Enter reason for appointment",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["patient"].queryset = (
            Patient.objects.select_related("user").all()
        )

        self.fields["doctor"].queryset = (
            Doctor.objects.select_related("user").all()
        )

        self.fields["patient"].empty_label = "Select Patient"
        self.fields["doctor"].empty_label = "Select Doctor"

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


class AppointmentStatusForm(forms.Form):

    status = forms.ChoiceField(
        choices=[],
        label="Appointment Status",
        widget=forms.Select(
            attrs={"class": "form-select"}
        ),
    )

    def __init__(self, *args, appointment, user, **kwargs):
        super().__init__(*args, **kwargs)

        available_statuses = []

        current_status = appointment.status
        user_role = getattr(user, "role", None)

        if user_role == "ADMIN":
            if current_status == Appointment.Status.PENDING:
                available_statuses = [
                    Appointment.Status.CONFIRMED,
                    Appointment.Status.CANCELLED,
                ]
            elif current_status == Appointment.Status.CONFIRMED:
                available_statuses = [
                    Appointment.Status.COMPLETED,
                    Appointment.Status.CANCELLED,
                ]

        elif user_role == "RECEPTIONIST":
            if current_status == Appointment.Status.PENDING:
                available_statuses = [
                    Appointment.Status.CONFIRMED,
                    Appointment.Status.CANCELLED,
                ]
            elif current_status == Appointment.Status.CONFIRMED:
                available_statuses = [
                    Appointment.Status.CANCELLED,
                ]

        elif user_role == "DOCTOR":
            if (
                current_status == Appointment.Status.CONFIRMED
                and appointment.doctor.user_id == user.pk
            ):
                available_statuses = [
                    Appointment.Status.COMPLETED,
                ]

        self.fields["status"].choices = [
            ("", "Select Status"),
            *[
                (status, Appointment.Status(status).label)
                for status in available_statuses
            ],
        ]