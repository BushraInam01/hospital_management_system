from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from accounts.models import CustomUser
from doctors.models import DoctorSchedule

from .models import Appointment


@transaction.atomic
def book_appointment(
    *,
    patient,
    doctor,
    appointment_date,
    start_time,
    end_time,
    reason,
    created_by,
):
    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to book an appointment."
        )

    allowed_roles = (
        CustomUser.Role.PATIENT,
        CustomUser.Role.RECEPTIONIST,
        CustomUser.Role.ADMIN,
    )

    if created_by.role not in allowed_roles:
        raise PermissionDenied(
            "You are not allowed to book appointments."
        )

    if (
        created_by.role == CustomUser.Role.PATIENT
        and patient.user_id != created_by.pk
    ):
        raise PermissionDenied(
            "Patients can only book their own appointments."
        )

    if appointment_date < timezone.localdate():
        raise ValidationError(
            "Appointment date cannot be in the past."
        )

    if start_time >= end_time:
        raise ValidationError(
            "Appointment end time must be later than start time."
        )

    doctor = type(doctor).objects.select_for_update().get(
        pk=doctor.pk
    )

    weekday_codes = [
        DoctorSchedule.WeekDay.MONDAY,
        DoctorSchedule.WeekDay.TUESDAY,
        DoctorSchedule.WeekDay.WEDNESDAY,
        DoctorSchedule.WeekDay.THURSDAY,
        DoctorSchedule.WeekDay.FRIDAY,
        DoctorSchedule.WeekDay.SATURDAY,
        DoctorSchedule.WeekDay.SUNDAY,
    ]

    selected_weekday = weekday_codes[appointment_date.weekday()]

    schedule = DoctorSchedule.objects.filter(
        doctor=doctor,
        day_of_week=selected_weekday,
        is_available=True,
    ).first()

    if not schedule:
        raise ValidationError(
            "Doctor is not available on the selected day."
        )

    if (
        start_time < schedule.start_time
        or end_time > schedule.end_time
    ):
        raise ValidationError(
            "Appointment time must be within doctor's available hours."
        )

    overlapping_appointment = Appointment.objects.filter(
        doctor=doctor,
        appointment_date=appointment_date,
        status__in=[
            Appointment.Status.PENDING,
            Appointment.Status.CONFIRMED,
        ],
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).exists()

    if overlapping_appointment:
        raise ValidationError(
            "Doctor already has an appointment during this time."
        )

    appointment = Appointment(
        patient=patient,
        doctor=doctor,
        appointment_date=appointment_date,
        start_time=start_time,
        end_time=end_time,
        reason=reason,
        status=Appointment.Status.PENDING,
    )

    appointment.full_clean()
    appointment.save()

    return appointment


@transaction.atomic
def update_appointment_status(
    *,
    appointment,
    status,
    updated_by,
):
    if not updated_by or not updated_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to update appointment status."
        )

    if status not in Appointment.Status.values:
        raise ValidationError("Invalid appointment status.")

    if updated_by.role == CustomUser.Role.ADMIN:
        allowed_statuses = (
            Appointment.Status.CONFIRMED,
            Appointment.Status.CANCELLED,
            Appointment.Status.COMPLETED,
        )

    elif updated_by.role == CustomUser.Role.RECEPTIONIST:
        allowed_statuses = (
            Appointment.Status.CONFIRMED,
            Appointment.Status.CANCELLED,
        )

    elif updated_by.role == CustomUser.Role.DOCTOR:
        allowed_statuses = (
            Appointment.Status.COMPLETED,
        )

        if appointment.doctor.user_id != updated_by.pk:
            raise PermissionDenied(
                "Doctors can only update their own appointments."
            )

    else:
        raise PermissionDenied(
            "You are not allowed to update appointment status."
        )

    if status not in allowed_statuses:
        raise PermissionDenied(
            "You are not allowed to set this appointment status."
        )

    locked_appointment = Appointment.objects.select_for_update().get(
        pk=appointment.pk
    )

    allowed_transitions = {
        Appointment.Status.PENDING: (
            Appointment.Status.CONFIRMED,
            Appointment.Status.CANCELLED,
        ),
        Appointment.Status.CONFIRMED: (
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
        ),
    }

    valid_next_statuses = allowed_transitions.get(
        locked_appointment.status,
        (),
    )

    if status not in valid_next_statuses:
        raise ValidationError(
            f"Appointment cannot be changed from "
            f"{locked_appointment.get_status_display()} to "
            f"{Appointment(status=status).get_status_display()}."
        )

    locked_appointment.status = status
    locked_appointment.save(update_fields=["status", "updated_at"])

    return locked_appointment