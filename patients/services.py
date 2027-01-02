import uuid

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied
from django.db import transaction

from appointments.models import Appointment
from patients.models import MedicalHistory, Patient


User = get_user_model()


def doctor_has_patient_access(*, doctor_user, patient):
    """
    Check whether a doctor has an appointment record with this patient.
    """

    return Appointment.objects.filter(
        doctor__user=doctor_user,
        patient=patient,
    ).exists()


@transaction.atomic
def register_patient(*, user_data, patient_data, created_by):
    """
    Securely create a patient account and patient profile.

    Only Admin and Receptionist users can register patients.
    Username is generated automatically if not provided.
    """

    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to register a patient."
        )

    if created_by.role not in (
        User.Role.ADMIN,
        User.Role.RECEPTIONIST,
    ):
        raise PermissionDenied(
            "Only Admin and Receptionist can register patients."
        )

    username = user_data.get("username")

    if not username:
        username = f"patient_{uuid.uuid4().hex}"

    password = user_data["password"]

    user = User(
        username=username,
        email=user_data.get("email", ""),
        first_name=user_data.get("first_name", ""),
        last_name=user_data.get("last_name", ""),
        role=User.Role.PATIENT,
    )

    validate_password(password, user=user)

    user.set_password(password)
    user.save()

    patient = Patient.objects.create(
        user=user,
        **patient_data,
    )

    return patient


@transaction.atomic
def create_medical_history(*, patient, history_data, created_by):
    """
    Create a medical history record for a patient.

    Admin can add history for any patient.
    Doctor can add history only for their own patients.
    """

    if not created_by or not created_by.is_authenticated:
        raise PermissionDenied(
            "Authentication is required to add medical history."
        )

    if created_by.role not in (
        User.Role.ADMIN,
        User.Role.DOCTOR,
    ):
        raise PermissionDenied(
            "Only Admin and Doctor can add medical history."
        )

    if not Patient.objects.filter(pk=patient.pk).exists():
        raise Patient.DoesNotExist(
            "The selected patient does not exist."
        )

    if (
        created_by.role == User.Role.DOCTOR
        and not doctor_has_patient_access(
            doctor_user=created_by,
            patient=patient,
        )
    ):
        raise PermissionDenied(
            "You can only add medical history for your own patients."
        )

    medical_history = MedicalHistory.objects.create(
        patient=patient,
        recorded_by=created_by,
        **history_data,
    )

    return medical_history