from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import MedicalHistory, Patient


User = get_user_model()


class PatientRegistrationSerializer(serializers.Serializer):

    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=150)
    last_name = serializers.CharField(max_length=150)

    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    father_name = serializers.CharField(max_length=150)
    date_of_birth = serializers.DateField()
    gender = serializers.ChoiceField(choices=Patient.Gender.choices)

    blood_group = serializers.ChoiceField(
        choices=Patient.BloodGroup.choices,
        required=False,
        allow_blank=True,
    )

    phone = serializers.CharField(max_length=20)
    address = serializers.CharField()

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError(
                "This email is already registered."
            )
        return value

    def create(self, validated_data):
        from .services import register_patient

        user_data = {
            "email": validated_data["email"],
            "first_name": validated_data["first_name"],
            "last_name": validated_data["last_name"],
            "password": validated_data["password"],
        }

        patient_data = {
            "father_name": validated_data["father_name"],
            "date_of_birth": validated_data["date_of_birth"],
            "gender": validated_data["gender"],
            "blood_group": validated_data.get("blood_group", ""),
            "phone": validated_data["phone"],
            "address": validated_data["address"],
        }

        return register_patient(
            user_data=user_data,
            patient_data=patient_data,
            created_by=self.context["request"].user,
        )


class PatientSerializer(serializers.ModelSerializer):

    class Meta:
        model = Patient
        fields = [
            "id",
            "user",
            "father_name",
            "date_of_birth",
            "gender",
            "blood_group",
            "phone",
            "address",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "created_at",
            "updated_at",
        ]


class MedicalHistorySerializer(serializers.ModelSerializer):

    class Meta:
        model = MedicalHistory
        fields = [
            "id",
            "patient",
            "condition",
            "description",
            "diagnosed_on",
            "recorded_by",
            "created_at",
        ]

        read_only_fields = [
            "id",
            "patient",
            "recorded_by",
            "created_at",
        ]

    def create(self, validated_data):
        from .services import create_medical_history

        return create_medical_history(
            patient=self.context["patient"],
            history_data=validated_data,
            created_by=self.context["request"].user,
        )
