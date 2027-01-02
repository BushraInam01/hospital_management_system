from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import render
from django.views import View

from appointments.models import Appointment
from patients.models import Patient


class DoctorPatientListView(LoginRequiredMixin, View):
    login_url = "login"

    def get(self, request):
        if request.user.role != "DOCTOR":
            raise PermissionDenied(
                "Only doctors can view their patient list."
            )

        patient_ids = (
            Appointment.objects
            .filter(doctor__user=request.user)
            .exclude(status=Appointment.Status.CANCELLED)
            .values_list("patient_id", flat=True)
            .distinct()
        )

        patients = (
            Patient.objects
            .filter(pk__in=patient_ids)
            .select_related("user")
            .order_by("user__first_name", "user__last_name")
        )

        return render(
            request,
            "patients/doctor_patient_list.html",
            {"patients": patients},
        )