from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):

    patient_name = serializers.CharField(
        source="patient.__str__",
        read_only=True,
    )

    doctor_name = serializers.CharField(
        source="doctor.__str__",
        read_only=True,
    )

    class Meta:
        model = Appointment

        fields = [
            "id",
            "patient",
            "patient_name",
            "doctor",
            "doctor_name",
            "appointment_date",
            "start_time",
            "end_time",
            "status",
            "reason",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "status",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        start_time = attrs.get(
            "start_time",
            getattr(self.instance, "start_time", None),
        )

        end_time = attrs.get(
            "end_time",
            getattr(self.instance, "end_time", None),
        )

        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError({
                "end_time": "Appointment end time must be later than start time."
            })

        return attrs


class AppointmentStatusSerializer(serializers.Serializer):

    status = serializers.ChoiceField(
        choices=Appointment.Status.choices,
    )