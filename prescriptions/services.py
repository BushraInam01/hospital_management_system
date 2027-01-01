from django.core.exceptions import (
    ObjectDoesNotExist,
    PermissionDenied,
    ValidationError,
)
from django.db import transaction

from accounts.models import CustomUser

from .models import LabReport, Prescription, PrescriptionItem


def check_authenticated_user(user):
    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication is required.")


def get_doctor_profile(user):
    check_authenticated_user(user)

    if user.role != CustomUser.Role.DOCTOR:
        raise PermissionDenied("Only doctors can perform this action.")

    try:
        return user.doctor_profile
    except ObjectDoesNotExist as error:
        raise ValidationError(
            "Doctor profile does not exist."
        ) from error


def get_patient_profile(patient):
    if not patient:
        raise ValidationError("A valid patient is required.")

    return patient


@transaction.atomic
def create_prescription(*, patient, items, notes, created_by):
    doctor = get_doctor_profile(created_by)
    patient = get_patient_profile(patient)

    if not items:
        raise ValidationError(
            "A prescription must contain at least one medicine."
        )

    prescription = Prescription.objects.create(
        patient=patient,
        doctor=doctor,
        notes=notes,
    )

    prescription_items = []

    for item in items:
        item_data = {
            key: value
            for key, value in item.items()
            if key not in ("id", "prescription", "DELETE")
        }

        prescription_items.append(
            PrescriptionItem(
                prescription=prescription,
                **item_data,
            )
        )

    PrescriptionItem.objects.bulk_create(prescription_items)

    return prescription


@transaction.atomic
def create_lab_report(
    *,
    patient,
    test_name,
    description,
    created_by,
):
    doctor = get_doctor_profile(created_by)
    patient = get_patient_profile(patient)

    return LabReport.objects.create(
        patient=patient,
        doctor=doctor,
        test_name=test_name,
        description=description,
        status=LabReport.Status.PENDING,
    )


@transaction.atomic
def update_lab_report(
    *,
    lab_report,
    result,
    report_file,
    status,
    updated_by,
):
    check_authenticated_user(updated_by)

    if updated_by.role not in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.DOCTOR,
    ):
        raise PermissionDenied(
            "Only Admin or Doctor can update lab reports."
        )

    if (
        updated_by.role == CustomUser.Role.DOCTOR
        and lab_report.doctor.user_id != updated_by.pk
    ):
        raise PermissionDenied(
            "Doctors can only update their own lab reports."
        )

    if status not in LabReport.Status.values:
        raise ValidationError("Invalid lab report status.")

    lab_report.result = result
    lab_report.status = status

    if report_file is not None:
        lab_report.report_file = report_file

    lab_report.full_clean()
    lab_report.save()

    return lab_report
