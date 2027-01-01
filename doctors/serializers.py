from rest_framework import serializers
from .models import Doctor, DoctorSchedule


class DoctorSerializer(serializers.ModelSerializer):

    user_name = serializers.CharField(
        source="user.get_full_name",
        read_only=True,
    )

    username = serializers.CharField(
        source="user.username",
        read_only=True,
    )

    class Meta:
        model = Doctor
        fields = [
            "id",
            "user",
            "user_name",
            "username",
            "specialization",
            "qualification",
            "experience_years",
            "consultation_fee",
            "phone",
            "bio",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


class DoctorScheduleSerializer(serializers.ModelSerializer):

    doctor_name = serializers.CharField(
        source="doctor.__str__",
        read_only=True,
    )

    class Meta:
        model = DoctorSchedule
        fields = [
            "id",
            "doctor",
            "doctor_name",
            "day_of_week",
            "start_time",
            "end_time",
            "is_available",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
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
                "end_time": "End time must be later than start time."
            })

        return attrs
