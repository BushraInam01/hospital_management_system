from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class Invoice(models.Model):

    class Status(models.TextChoices):
        UNPAID = "UNPAID", "Unpaid"
        PAID = "PAID", "Paid"
        CANCELLED = "CANCELLED", "Cancelled"

    appointment = models.OneToOneField(
        "appointments.Appointment",
        on_delete=models.PROTECT,
        related_name="invoice",
    )
    patient = models.ForeignKey(
        "patients.Patient",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    doctor = models.ForeignKey(
        "doctors.Doctor",
        on_delete=models.PROTECT,
        related_name="invoices",
    )
    invoice_number = models.CharField(
        max_length=30,
        unique=True,
        editable=False,
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID,
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-issued_at"]

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            from django.utils import timezone

            timestamp = timezone.now().strftime("%Y%m%d%H%M%S%f")
            self.invoice_number = f"INV-{timestamp}"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.invoice_number} - {self.patient}"
