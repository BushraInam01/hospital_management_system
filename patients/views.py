
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrReceptionist

from .forms import MedicalHistoryForm, PatientRegistrationForm
from .models import MedicalHistory, Patient
from .serializers import (
    MedicalHistorySerializer,
    PatientRegistrationSerializer,
)
from .services import (
    create_medical_history,
    doctor_has_patient_access,
    register_patient,
)


class PatientRegistrationAPIView(APIView):
    permission_classes = [
        IsAuthenticated,
        IsAdminOrReceptionist,
    ]

    def post(self, request):
        serializer = PatientRegistrationSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        patient = serializer.save()

        return Response(
            {
                "message": "Patient registered successfully.",
                "patient_id": patient.id,
                "username": patient.user.username,
            },
            status=status.HTTP_201_CREATED,
        )


class PatientRegistrationView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    login_url = "login"

    def test_func(self):
        return self.request.user.role in ("ADMIN", "RECEPTIONIST")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "Only Admin and Receptionist can register patients."
            )

        return super().handle_no_permission()

    def get(self, request):
        form = PatientRegistrationForm()

        return render(
            request,
            "patients/patient_registration.html",
            {"form": form},
        )

    def post(self, request):
        form = PatientRegistrationForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data

            user_data = {
                "email": data["email"],
                "first_name": data["first_name"],
                "last_name": data["last_name"],
                "password": data["password"],
            }

            patient_data = {
                "father_name": data["father_name"],
                "date_of_birth": data["date_of_birth"],
                "gender": data["gender"],
                "blood_group": data.get("blood_group", ""),
                "phone": data["phone"],
                "address": data["address"],
            }

            try:
                patient = register_patient(
                    user_data=user_data,
                    patient_data=patient_data,
                    created_by=request.user,
                )

            except ValidationError as exc:
                form.add_error(None, exc)

            except IntegrityError:
                form.add_error(
                    None,
                    "Registration could not be completed. Please check the details.",
                )

            else:
                messages.success(
                    request,
                    f"Patient registered successfully. Username: {patient.user.username}",
                )
                return redirect("patient-register")

        return render(
            request,
            "patients/patient_registration.html",
            {"form": form},
        )


class PatientMedicalHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, patient_id):
        patient = get_object_or_404(
            Patient.objects.select_related("user"),
            pk=patient_id,
        )

        if request.user.role == "ADMIN":
            pass

        elif request.user.role == "DOCTOR":
            if not doctor_has_patient_access(
                doctor_user=request.user,
                patient=patient,
            ):
                return Response(
                    {
                        "detail": (
                            "You can only view medical history "
                            "of your own patients."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        elif (
            request.user.role == "PATIENT"
            and patient.user_id == request.user.id
        ):
            pass

        else:
            return Response(
                {
                    "detail": (
                        "You do not have permission to view "
                        "this medical history."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        histories = MedicalHistory.objects.filter(
            patient=patient
        ).select_related("recorded_by")

        serializer = MedicalHistorySerializer(
            histories,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request, patient_id):
        if request.user.role not in ("ADMIN", "DOCTOR"):
            return Response(
                {"detail": "Only Admin and Doctor can add medical history."},
                status=status.HTTP_403_FORBIDDEN,
            )

        patient = get_object_or_404(Patient, pk=patient_id)

        if (
            request.user.role == "DOCTOR"
            and not doctor_has_patient_access(
                doctor_user=request.user,
                patient=patient,
            )
        ):
            return Response(
                {
                    "detail": (
                        "You can only add medical history "
                        "for your own patients."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = MedicalHistorySerializer(
            data=request.data,
            context={
                "request": request,
                "patient": patient,
            },
        )

        serializer.is_valid(raise_exception=True)
        medical_history = serializer.save()

        return Response(
            {
                "message": "Medical history added successfully.",
                "medical_history": MedicalHistorySerializer(
                    medical_history
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PatientMedicalHistoryListView(LoginRequiredMixin, View):
    login_url = "login"

    def get(self, request, patient_id):
        patient = get_object_or_404(
            Patient.objects.select_related("user"),
            pk=patient_id,
        )

        if request.user.role == "ADMIN":
            pass

        elif request.user.role == "DOCTOR":
            if not doctor_has_patient_access(
                doctor_user=request.user,
                patient=patient,
            ):
                raise PermissionDenied(
                    "You can only view medical history of your own patients."
                )

        elif (
            request.user.role == "PATIENT"
            and patient.user_id == request.user.id
        ):
            pass

        else:
            raise PermissionDenied(
                "You do not have permission to view this medical history."
            )

        histories = MedicalHistory.objects.filter(
            patient=patient
        ).select_related("recorded_by").order_by("-created_at")

        return render(
            request,
            "patients/medical_history_list.html",
            {
                "patient": patient,
                "histories": histories,
                "can_add_history": request.user.role in ("ADMIN", "DOCTOR"),
            },
        )


class PatientMedicalHistoryCreateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    login_url = "login"

    def test_func(self):
        return self.request.user.role in ("ADMIN", "DOCTOR")

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "Only Admin and Doctor can add medical history."
            )

        return super().handle_no_permission()

    def get_patient(self, patient_id):
        patient = get_object_or_404(Patient, pk=patient_id)

        if (
            self.request.user.role == "DOCTOR"
            and not doctor_has_patient_access(
                doctor_user=self.request.user,
                patient=patient,
            )
        ):
            raise PermissionDenied(
                "You can only add medical history for your own patients."
            )

        return patient

    def get(self, request, patient_id):
        patient = self.get_patient(patient_id)

        form = MedicalHistoryForm()

        return render(
            request,
            "patients/medical_history_form.html",
            {
                "patient": patient,
                "form": form,
            },
        )

    def post(self, request, patient_id):
        patient = self.get_patient(patient_id)

        form = MedicalHistoryForm(request.POST)

        if form.is_valid():
            try:
                create_medical_history(
                    patient=patient,
                    history_data=form.cleaned_data,
                    created_by=request.user,
                )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(
                    request,
                    "Medical history added successfully.",
                )
                return redirect(
                    "patient-medical-history",
                    patient_id=patient.id,
                )

        return render(
            request,
            "patients/medical_history_form.html",
            {
                "patient": patient,
                "form": form,
            },
        )
