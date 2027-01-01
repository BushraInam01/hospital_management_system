from django import forms

from billing.models import Invoice


class InvoiceCreateForm(forms.Form):
    appointment = forms.ModelChoiceField(
        queryset=None,
        empty_label="Select Appointment",
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        from appointments.models import Appointment

        self.fields["appointment"].queryset = (
            Appointment.objects
            .filter(status__in=["PENDING", "CONFIRMED"])
            .select_related(
                "patient__user",
                "doctor__user",
            )
            .order_by("appointment_date", "start_time")
        )


class InvoiceStatusForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ["status"]
        widgets = {
            "status": forms.Select(
                attrs={"class": "form-control"}
            )
        }
