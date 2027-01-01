from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction

from accounts.models import CustomUser
from billing.models import Invoice


def create_invoice(*, appointment, created_by):
    if not created_by.is_authenticated:
        raise PermissionDenied("Authentication required.")

    if created_by.role not in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.RECEPTIONIST,
    ):
        raise PermissionDenied(
            "Only Admin and Receptionist can generate invoices."
        )

    if appointment.status == "CANCELLED":
        raise ValidationError(
            "Invoice cannot be generated for a cancelled appointment."
        )

    if Invoice.objects.filter(appointment=appointment).exists():
        raise ValidationError(
            "An invoice already exists for this appointment."
        )

    with transaction.atomic():
        try:
            invoice = Invoice.objects.create(
                appointment=appointment,
                patient=appointment.patient,
                doctor=appointment.doctor,
                amount=appointment.doctor.consultation_fee,
            )
        except IntegrityError:
            raise ValidationError(
                "An invoice already exists for this appointment."
            )

    return invoice


def update_invoice_status(*, invoice, status, updated_by):
    if not updated_by.is_authenticated:
        raise PermissionDenied("Authentication required.")

    if updated_by.role not in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.RECEPTIONIST,
    ):
        raise PermissionDenied(
            "Only Admin and Receptionist can update invoice status."
        )

    valid_statuses = Invoice.Status.values

    if status not in valid_statuses:
        raise ValidationError("Invalid invoice status.")

    if invoice.status == Invoice.Status.CANCELLED:
        raise ValidationError(
            "Cancelled invoices cannot be updated."
        )

    invoice.status = status
    invoice.save(update_fields=["status", "updated_at"])

    return invoice
