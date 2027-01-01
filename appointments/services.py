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
    # 1. Authentication check
    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to book an appointment."
        )

    # 2. Only Patient, Receptionist and Admin can book appointments
    allowed_roles = (
        CustomUser.Role.PATIENT,
        CustomUser.Role.RECEPTIONIST,
        CustomUser.Role.ADMIN,
    )

    if created_by.role not in allowed_roles:
        raise PermissionDenied(
            "You are not allowed to book appointments."
        )

    # 3. Patient can only book their own appointment
    if (
        created_by.role == CustomUser.Role.PATIENT
        and patient.user_id != created_by.pk
    ):
        raise PermissionDenied(
            "Patients can only book their own appointments."
        )

    # 4. Appointment date cannot be in the past
    if appointment_date < timezone.localdate():
        raise ValidationError(
            "Appointment date cannot be in the past."
        )

    # 5. Validate appointment time
    if start_time >= end_time:
        raise ValidationError(
            "Appointment end time must be later than start time."
        )

    # 6. Lock doctor record during booking
    doctor = type(doctor).objects.select_for_update().get(
        pk=doctor.pk
    )

    # 7. Find doctor's schedule for selected weekday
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

    # 8. Appointment must fit inside doctor's working hours
    if (
        start_time < schedule.start_time
        or end_time > schedule.end_time
    ):
        raise ValidationError(
            "Appointment time must be within doctor's available hours."
        )

    # 9. Check overlapping active appointments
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

    # 10. Create appointment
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
