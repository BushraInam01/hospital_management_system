from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.views.generic import TemplateView

from rest_framework.response import Response
from rest_framework.views import APIView

from appointments.models import Appointment
from billing.models import Invoice
from doctors.models import Doctor
from patients.models import MedicalHistory, Patient
from prescriptions.models import LabReport, Prescription

from .models import CustomUser
from .permissions import (
    IsAdmin,
    IsDoctor,
    IsPatient,
    IsReceptionist,
)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/dashboard.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        today = timezone.localdate()

        context["role"] = user.role
        context["role_display"] = user.get_role_display()
        context["today"] = today

        # Role-based appointment visibility.
        appointments = Appointment.objects.select_related(
            "patient__user",
            "doctor__user",
        )

        if user.role == CustomUser.Role.PATIENT:
            appointments = appointments.filter(patient__user=user)

        elif user.role == CustomUser.Role.DOCTOR:
            appointments = appointments.filter(doctor__user=user)

        elif user.role not in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
        ):
            appointments = appointments.none()

        # Recent appointments.
        context["recent_appointments"] = appointments.order_by(
            "-appointment_date",
            "-start_time",
        )[:6]

        # Appointment status statistics.
        status_counts = {
            "PENDING": appointments.filter(
                status=Appointment.Status.PENDING
            ).count(),
            "CONFIRMED": appointments.filter(
                status=Appointment.Status.CONFIRMED
            ).count(),
            "COMPLETED": appointments.filter(
                status=Appointment.Status.COMPLETED
            ).count(),
            "CANCELLED": appointments.filter(
                status=Appointment.Status.CANCELLED
            ).count(),
        }

        total_status_appointments = sum(status_counts.values())

        # Calculate percentages safely in Python.
        status_percentages = {
            status: round(
                (count / total_status_appointments) * 100
            ) if total_status_appointments else 0
            for status, count in status_counts.items()
        }

        context["appointment_status_counts"] = status_counts
        context["appointment_status_percentages"] = status_percentages
        context["appointment_status_total"] = total_status_appointments

        context["upcoming_appointments_count"] = appointments.filter(
            appointment_date__gte=today,
            status__in=[
                Appointment.Status.PENDING,
                Appointment.Status.CONFIRMED,
            ],
        ).count()

        # Role-based dashboard statistics.
        if user.role in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
        ):
            context["stats"] = [
                {
                    "label": "Total Patients",
                    "count": Patient.objects.count(),
                    "url": "patient-register",
                    "link_text": "Register Patient",
                    "icon": "bi-people",
                    "color": "blue",
                },
                {
                    "label": "Total Doctors",
                    "count": Doctor.objects.count(),
                    "url": "doctor-register",
                    "link_text": "View Doctors",
                    "icon": "bi-person-badge",
                    "color": "green",
                },
                {
                    "label": "Appointments",
                    "count": appointments.count(),
                    "url": "appointment-list",
                    "link_text": "View Appointments",
                    "icon": "bi-calendar2-check",
                    "color": "purple",
                },
                {
                    "label": "Invoices",
                    "count": Invoice.objects.count(),
                    "url": "invoice-list",
                    "link_text": "View Invoices",
                    "icon": "bi-receipt",
                    "color": "orange",
                },
                {
                    "label": "Prescriptions",
                    "count": Prescription.objects.count(),
                    "url": "prescription-list",
                    "link_text": "View Prescriptions",
                    "icon": "bi-prescription2",
                    "color": "teal",
                },
                {
                    "label": "Lab Reports",
                    "count": LabReport.objects.count(),
                    "url": "lab-report-list",
                    "link_text": "View Lab Reports",
                    "icon": "bi-file-earmark-medical",
                    "color": "red",
                },
            ]

        elif user.role == CustomUser.Role.DOCTOR:
            context["stats"] = [
                {
                    "label": "My Appointments",
                    "count": appointments.count(),
                    "url": "appointment-list",
                    "link_text": "View Appointments",
                    "icon": "bi-calendar2-check",
                    "color": "blue",
                },
                {
                    "label": "My Patients",
                    "count": appointments.values(
                        "patient_id"
                    ).distinct().count(),
                    "url": "appointment-list",
                    "link_text": "View Patients",
                    "icon": "bi-people",
                    "color": "green",
                },
                {
                    "label": "My Prescriptions",
                    "count": Prescription.objects.filter(
                        doctor__user=user
                    ).count(),
                    "url": "prescription-list",
                    "link_text": "View Prescriptions",
                    "icon": "bi-prescription2",
                    "color": "purple",
                },
                {
                    "label": "My Lab Reports",
                    "count": LabReport.objects.filter(
                        doctor__user=user
                    ).count(),
                    "url": "lab-report-list",
                    "link_text": "View Lab Reports",
                    "icon": "bi-file-earmark-medical",
                    "color": "orange",
                },
            ]

        elif user.role == CustomUser.Role.PATIENT:
            patient_profile = getattr(
                user,
                "patient_profile",
                None,
            )

            context["stats"] = [
                {
                    "label": "My Appointments",
                    "count": appointments.count(),
                    "url": "appointment-list",
                    "link_text": "View Appointments",
                    "icon": "bi-calendar2-check",
                    "color": "blue",
                },
                {
                    "label": "My Prescriptions",
                    "count": Prescription.objects.filter(
                        patient__user=user
                    ).count(),
                    "url": "prescription-list",
                    "link_text": "View Prescriptions",
                    "icon": "bi-prescription2",
                    "color": "green",
                },
                {
                    "label": "My Lab Reports",
                    "count": LabReport.objects.filter(
                        patient__user=user
                    ).count(),
                    "url": "lab-report-list",
                    "link_text": "View Lab Reports",
                    "icon": "bi-file-earmark-medical",
                    "color": "purple",
                },
                {
                    "label": "My Invoices",
                    "count": Invoice.objects.filter(
                        patient__user=user
                    ).count(),
                    "url": "invoice-list",
                    "link_text": "View Invoices",
                    "icon": "bi-receipt",
                    "color": "orange",
                },
            ]

            context["medical_history_count"] = (
                MedicalHistory.objects.filter(
                    patient=patient_profile
                ).count()
                if patient_profile
                else 0
            )

        # Role-specific quick actions.
        if user.role == CustomUser.Role.ADMIN:
            context["quick_actions"] = [
                {
                    "label": "Register Patient",
                    "description": "Add a new patient record",
                    "url": "patient-register",
                    "icon": "bi-person-plus",
                },
                {
                    "label": "Register Doctor",
                    "description": "Add a doctor to the hospital",
                    "url": "doctor-register",
                    "icon": "bi-person-badge",
                },
                {
                    "label": "Book Appointment",
                    "description": "Schedule a patient visit",
                    "url": "appointment-book",
                    "icon": "bi-calendar-plus",
                },
                {
                    "label": "Generate Invoice",
                    "description": "Create an appointment invoice",
                    "url": "invoice-create",
                    "icon": "bi-receipt",
                },
            ]

        elif user.role == CustomUser.Role.RECEPTIONIST:
            context["quick_actions"] = [
                {
                    "label": "Register Patient",
                    "description": "Add a new patient record",
                    "url": "patient-register",
                    "icon": "bi-person-plus",
                },
                {
                    "label": "Book Appointment",
                    "description": "Schedule a patient visit",
                    "url": "appointment-book",
                    "icon": "bi-calendar-plus",
                },
                {
                    "label": "Generate Invoice",
                    "description": "Create an appointment invoice",
                    "url": "invoice-create",
                    "icon": "bi-receipt",
                },
                {
                    "label": "View Appointments",
                    "description": "Review scheduled appointments",
                    "url": "appointment-list",
                    "icon": "bi-calendar2-check",
                },
            ]

        elif user.role == CustomUser.Role.DOCTOR:
            context["quick_actions"] = [
                {
                    "label": "Create Prescription",
                    "description": "Prepare a patient prescription",
                    "url": "prescription-create",
                    "icon": "bi-prescription2",
                },
                {
                    "label": "Request Lab Report",
                    "description": "Create a laboratory report request",
                    "url": "lab-report-request",
                    "icon": "bi-file-earmark-medical",
                },
                {
                    "label": "View Appointments",
                    "description": "Review your appointments",
                    "url": "appointment-list",
                    "icon": "bi-calendar2-check",
                },
            ]

        elif user.role == CustomUser.Role.PATIENT:
            context["quick_actions"] = [
                {
                    "label": "View Doctors",
                    "description": "Explore available doctors",
                    "url": "doctor-list",
                    "icon": "bi-person-badge",
                },
                {
                    "label": "Book Appointment",
                    "description": "Schedule your next visit",
                    "url": "appointment-book",
                    "icon": "bi-calendar-plus",
                },
                {
                    "label": "View Prescriptions",
                    "description": "Review your prescriptions",
                    "url": "prescription-list",
                    "icon": "bi-prescription2",
                },
            ]

        return context


# Existing DRF dashboard APIs — preserved.


class AdminDashboardAPIView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        return Response({
            "message": "Welcome to Admin Dashboard API",
            "role": request.user.role,
        })


class DoctorDashboardAPIView(APIView):
    permission_classes = [IsDoctor]

    def get(self, request):
        return Response({
            "message": "Welcome to Doctor Dashboard API",
            "role": request.user.role,
        })


class PatientDashboardAPIView(APIView):
    permission_classes = [IsPatient]

    def get(self, request):
        return Response({
            "message": "Welcome to Patient Dashboard API",
            "role": request.user.role,
        })


class ReceptionistDashboardAPIView(APIView):
    permission_classes = [IsReceptionist]

    def get(self, request):
        return Response({
            "message": "Welcome to Receptionist Dashboard API",
            "role": request.user.role,
        })
