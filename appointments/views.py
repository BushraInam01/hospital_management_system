from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from rest_framework import generics, serializers, status
from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.models import CustomUser
from patients.models import Patient

from .forms import AppointmentBookingForm, AppointmentStatusForm
from .models import Appointment
from .serializers import (
    AppointmentSerializer,
    AppointmentStatusSerializer,
)
from .services import book_appointment, update_appointment_status


def get_user_appointments(user):
    appointments = Appointment.objects.select_related(
        "patient",
        "patient__user",
        "doctor",
        "doctor__user",
    )

    if user.role == CustomUser.Role.PATIENT:
        return appointments.filter(patient__user=user)

    if user.role == CustomUser.Role.DOCTOR:
        return appointments.filter(doctor__user=user)

    if user.role in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.RECEPTIONIST,
    ):
        return appointments

    return appointments.none()


class AppointmentBookingView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):

    def test_func(self):
        return self.request.user.role in (
            CustomUser.Role.PATIENT,
            CustomUser.Role.RECEPTIONIST,
            CustomUser.Role.ADMIN,
        )

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "You are not allowed to book appointments."
            )
        return super().handle_no_permission()

    def get(self, request):
        form = AppointmentBookingForm()

        if request.user.role == CustomUser.Role.PATIENT:
            form.fields["patient"].queryset = Patient.objects.filter(
                user=request.user
            )

        return render(
            request,
            "appointments/appointment_booking.html",
            {"form": form},
        )

    def post(self, request):
        form = AppointmentBookingForm(request.POST)

        if request.user.role == CustomUser.Role.PATIENT:
            form.fields["patient"].queryset = Patient.objects.filter(
                user=request.user
            )

        if form.is_valid():
            try:
                book_appointment(
                    patient=form.cleaned_data["patient"],
                    doctor=form.cleaned_data["doctor"],
                    appointment_date=form.cleaned_data["appointment_date"],
                    start_time=form.cleaned_data["start_time"],
                    end_time=form.cleaned_data["end_time"],
                    reason=form.cleaned_data["reason"],
                    created_by=request.user,
                )

            except ValidationError as error:
                form.add_error(None, error)

            else:
                messages.success(
                    request,
                    "Appointment booked successfully.",
                )
                return redirect("appointment-list")

        return render(
            request,
            "appointments/appointment_booking.html",
            {"form": form},
        )


class AppointmentListView(LoginRequiredMixin, View):

    def get(self, request):
        appointments = get_user_appointments(request.user)

        return render(
            request,
            "appointments/appointment_list.html",
            {"appointments": appointments},
        )


class AppointmentStatusUpdateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):

    def test_func(self):
        return self.request.user.role in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
            CustomUser.Role.DOCTOR,
        )

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "You are not allowed to update appointment status."
            )
        return super().handle_no_permission()

    def get_queryset(self):
        return get_user_appointments(self.request.user)

    def get_appointment(self):
        return get_object_or_404(
            self.get_queryset(),
            pk=self.kwargs["pk"],
        )

    def get(self, request, pk):
        appointment = self.get_appointment()

        form = AppointmentStatusForm(
            appointment=appointment,
            user=request.user,
        )

        return render(
            request,
            "appointments/appointment_status_form.html",
            {
                "appointment": appointment,
                "form": form,
            },
        )

    def post(self, request, pk):
        appointment = self.get_appointment()

        form = AppointmentStatusForm(
            request.POST,
            appointment=appointment,
            user=request.user,
        )

        if form.is_valid():
            try:
                update_appointment_status(
                    appointment=appointment,
                    status=form.cleaned_data["status"],
                    updated_by=request.user,
                )

            except ValidationError as error:
                form.add_error(None, error)

            else:
                messages.success(
                    request,
                    "Appointment status updated successfully.",
                )
                return redirect("appointment-list")

        return render(
            request,
            "appointments/appointment_status_form.html",
            {
                "appointment": appointment,
                "form": form,
            },
        )


class AppointmentListCreateAPIView(generics.ListCreateAPIView):

    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_user_appointments(self.request.user)

    def create(self, request, *args, **kwargs):
        if request.user.role not in (
            CustomUser.Role.PATIENT,
            CustomUser.Role.RECEPTIONIST,
            CustomUser.Role.ADMIN,
        ):
            raise DRFPermissionDenied(
                "You are not allowed to book appointments."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            appointment = book_appointment(
                patient=serializer.validated_data["patient"],
                doctor=serializer.validated_data["doctor"],
                appointment_date=serializer.validated_data["appointment_date"],
                start_time=serializer.validated_data["start_time"],
                end_time=serializer.validated_data["end_time"],
                reason=serializer.validated_data["reason"],
                created_by=request.user,
            )

        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        except PermissionDenied as error:
            raise DRFPermissionDenied(str(error)) from error

        output_serializer = self.get_serializer(appointment)

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class AppointmentStatusAPIView(generics.GenericAPIView):

    serializer_class = AppointmentStatusSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_user_appointments(self.request.user)

    def patch(self, request, *args, **kwargs):
        appointment = get_object_or_404(
            self.get_queryset(),
            pk=kwargs["pk"],
        )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            updated_appointment = update_appointment_status(
                appointment=appointment,
                status=serializer.validated_data["status"],
                updated_by=request.user,
            )

        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        except PermissionDenied as error:
            raise DRFPermissionDenied(str(error)) from error

        output_serializer = AppointmentSerializer(
            updated_appointment,
            context=self.get_serializer_context(),
        )

        return Response(
            output_serializer.data,
            status=status.HTTP_200_OK,
        )