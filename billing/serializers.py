from rest_framework import serializers

from appointments.models import Appointment
from billing.models import Invoice
from billing.services import create_invoice, update_invoice_status


class InvoiceSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(
        source="patient.user.get_full_name",
        read_only=True,
    )
    doctor_name = serializers.CharField(
        source="doctor.user.get_full_name",
        read_only=True,
    )
    invoice_number = serializers.CharField(read_only=True)

    class Meta:
        model = Invoice
        fields = [
            "id",
            "invoice_number",
            "appointment",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "amount",
            "status",
            "issued_at",
        ]
        read_only_fields = [
            "patient",
            "doctor",
            "amount",
            "invoice_number",
            "issued_at",
        ]

    def create(self, validated_data):
        appointment = validated_data["appointment"]

        return create_invoice(
            appointment=appointment,
            created_by=self.context["request"].user,
        )


class InvoiceStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Invoice
        fields = ["status"]

    def validate(self, attrs):
        if "status" not in attrs:
            raise serializers.ValidationError({
                "status": "This field is required."
            })

        return attrs

    def update(self, instance, validated_data):
        return update_invoice_status(
            invoice=instance,
            status=validated_data["status"],
            updated_by=self.context["request"].user,
        )