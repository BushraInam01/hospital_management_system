from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from .models import Doctor, DoctorSchedule


User = get_user_model()


@transaction.atomic
def create_doctor(*, user, doctor_data, created_by):
    """
    Create a doctor profile.

    Only Admin users can create doctor profiles.
    The selected user must have the DOCTOR role.
    """

    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to create a doctor profile."
        )

    if created_by.role != User.Role.ADMIN:
        raise PermissionDenied(
            "Only Admin can create doctor profiles."
        )

    if user.role != User.Role.DOCTOR:
        raise ValidationError(
            "Selected user must have the Doctor role."
        )

    if Doctor.objects.filter(user=user).exists():
        raise ValidationError(
            "A doctor profile already exists for this user."
        )

    doctor = Doctor.objects.create(
        user=user,
        **doctor_data,
    )

    return doctor


@transaction.atomic
def create_doctor_schedule(*, doctor, schedule_data, created_by):
    """
    Create a weekly schedule for a doctor.

    Only Admin users can create doctor schedules.
    """

    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to create doctor schedules."
        )

    if created_by.role != User.Role.ADMIN:
        raise PermissionDenied(
            "Only Admin can create doctor schedules."
        )

    schedule = DoctorSchedule(
        doctor=doctor,
        **schedule_data,
    )

    # Validate model fields and working hours.
    schedule.full_clean()

    try:
        schedule.save()
    except IntegrityError as error:
        raise ValidationError(
            "A schedule already exists for this doctor on this day."
        ) from error

    return schedule
