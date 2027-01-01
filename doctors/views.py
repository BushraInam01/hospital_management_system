from django.contrib import messages
from django.contrib.auth.mixins import (
    LoginRequiredMixin,
    UserPassesTestMixin,
)
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import redirect, render
from django.views import View
from django.views.generic import ListView

from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsAdmin
from .forms import DoctorRegistrationForm, DoctorScheduleForm
from .models import Doctor, DoctorSchedule
from .serializers import DoctorScheduleSerializer, DoctorSerializer
from .services import create_doctor, create_doctor_schedule


class DoctorListView(LoginRequiredMixin, ListView):
    model = Doctor
    template_name = "doctors/doctor_list.html"
    context_object_name = "doctors"

    def get_queryset(self):
        return Doctor.objects.select_related("user").order_by(
            "user__first_name",
            "user__last_name",
        )


class DoctorRegistrationView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    template_name = "doctors/doctor_registration.html"

    def test_func(self):
        return self.request.user.role == "ADMIN"

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "Only Admin can register doctor profiles."
            )
        return super().handle_no_permission()

    def get(self, request):
        form = DoctorRegistrationForm()
        return render(request, self.template_name, {"form": form})

    def post(self, request):
        form = DoctorRegistrationForm(request.POST)

        if form.is_valid():
            try:
                doctor = create_doctor(
                    user=form.cleaned_data["user"],
                    doctor_data={
                        field: form.cleaned_data[field]
                        for field in (
                            "specialization",
                            "qualification",
                            "experience_years",
                            "consultation_fee",
                            "phone",
                            "bio",
                        )
                    },
                    created_by=request.user,
                )
            except ValidationError as error:
                form.add_error(None, error)
            else:
                doctor_name = (
                    doctor.user.get_full_name()
                    or doctor.user.username
                )
                messages.success(
                    request,
                    f"Doctor profile for {doctor_name} created successfully.",
                )
                return redirect("doctor-register")

        return render(request, self.template_name, {"form": form})


class DoctorScheduleView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    template_name = "doctors/doctor_schedule.html"

    def test_func(self):
        return self.request.user.role == "ADMIN"

    def handle_no_permission(self):
        if self.request.user.is_authenticated:
            raise PermissionDenied(
                "Only Admin can manage doctor schedules."
            )
        return super().handle_no_permission()

    def get(self, request):
        form = DoctorScheduleForm()
        schedules = DoctorSchedule.objects.select_related(
            "doctor",
            "doctor__user",
        ).all()

        return render(
            request,
            self.template_name,
            {"form": form, "schedules": schedules},
        )

    def post(self, request):
        form = DoctorScheduleForm(request.POST)

        if form.is_valid():
            try:
                schedule = create_doctor_schedule(
                    doctor=form.cleaned_data["doctor"],
                    schedule_data={
                        field: form.cleaned_data[field]
                        for field in (
                            "day_of_week",
                            "start_time",
                            "end_time",
                            "is_available",
                        )
                    },
                    created_by=request.user,
                )
            except ValidationError as error:
                form.add_error(None, error)
            else:
                messages.success(
                    request,
                    (
                        f"Schedule for {schedule.doctor} on "
                        f"{schedule.get_day_of_week_display()} "
                        "created successfully."
                    ),
                )
                return redirect("doctor-schedule")

        schedules = DoctorSchedule.objects.select_related(
            "doctor",
            "doctor__user",
        ).all()

        return render(
            request,
            self.template_name,
            {"form": form, "schedules": schedules},
        )


class DoctorListCreateAPIView(generics.ListCreateAPIView):
    queryset = Doctor.objects.select_related("user").all()
    serializer_class = DoctorSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdmin()]
        return [permission() for permission in self.permission_classes]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            doctor = create_doctor(
                user=serializer.validated_data["user"],
                doctor_data={
                    field: serializer.validated_data[field]
                    for field in (
                        "specialization",
                        "qualification",
                        "experience_years",
                        "consultation_fee",
                        "phone",
                        "bio",
                    )
                },
                created_by=request.user,
            )
        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        output_serializer = self.get_serializer(doctor)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class DoctorScheduleListCreateAPIView(generics.ListCreateAPIView):
    queryset = DoctorSchedule.objects.select_related(
        "doctor",
        "doctor__user",
    ).all()
    serializer_class = DoctorScheduleSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsAdmin()]
        return [permission() for permission in self.permission_classes]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            schedule = create_doctor_schedule(
                doctor=serializer.validated_data["doctor"],
                schedule_data={
                    field: serializer.validated_data[field]
                    for field in (
                        "day_of_week",
                        "start_time",
                        "end_time",
                        "is_available",
                    )
                },
                created_by=request.user,
            )
        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        output_serializer = self.get_serializer(schedule)
        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )
