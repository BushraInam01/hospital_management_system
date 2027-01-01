from rest_framework import serializers
from rest_framework.reverse import reverse

from .models import LabReport, Prescription, PrescriptionItem
from .validators import validate_lab_report_file


class PrescriptionItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrescriptionItem
        fields = [
            "id",
            "medicine_name",
            "dosage",
            "frequency",
            "duration",
            "instructions",
        ]
        read_only_fields = ["id"]


class PrescriptionSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(
        source="patient.__str__",
        read_only=True,
    )
    doctor_name = serializers.CharField(
        source="doctor.__str__",
        read_only=True,
    )
    items = PrescriptionItemSerializer(many=True)

    class Meta:
        model = Prescription
        fields = [
            "id",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "items",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "doctor",
            "created_at",
            "updated_at",
        ]

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError(
                "At least one medicine is required."
            )
        return value


class LabReportSerializer(serializers.ModelSerializer):
    patient_name = serializers.CharField(
        source="patient.__str__",
        read_only=True,
    )
    doctor_name = serializers.CharField(
        source="doctor.__str__",
        read_only=True,
    )
    report_download_url = serializers.SerializerMethodField()

    class Meta:
        model = LabReport
        fields = [
            "id",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "test_name",
            "description",
            "result",
            "report_download_url",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "doctor",
            "result",
            "status",
            "created_at",
            "updated_at",
        ]

    def get_report_download_url(self, obj):
        if not obj.report_file:
            return None

        request = self.context.get("request")

        return reverse(
            "lab-report-download",
            kwargs={"pk": obj.pk},
            request=request,
        )


class LabReportUpdateSerializer(serializers.ModelSerializer):
    report_file = serializers.FileField(
        required=False,
        allow_null=True,
    )

    class Meta:
        model = LabReport
        fields = [
            "result",
            "report_file",
            "status",
        ]

    def validate_report_file(self, value):
        if value is not None:
            validate_lab_report_file(value)

        return value
