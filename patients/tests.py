from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import MedicalHistory, Patient


User = get_user_model()


class PatientRegistrationAPITests(APITestCase):

    registration_url = "/api/patients/register/"

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_test",
            password="SecurePass123!",
            role=User.Role.ADMIN,
        )

        self.receptionist = User.objects.create_user(
            username="receptionist_test_user",
            password="SecurePass123!",
            role=User.Role.RECEPTIONIST,
        )

        self.doctor = User.objects.create_user(
            username="doctor_test_user",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="patient_test_user",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.patient_data = {
            "email": "newpatient@example.com",
            "first_name": "Ahmed",
            "last_name": "Ali",
            "father_name": "Muhammad Ali",
            "password": "StrongPassword@123",
            "date_of_birth": "2000-05-15",
            "gender": "MALE",
            "blood_group": "O+",
            "phone": "03001234567",
            "address": "Bahawalpur, Pakistan",
        }

    def test_admin_can_register_patient(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(
            Patient.objects.filter(
                user__email="newpatient@example.com"
            ).exists()
        )

        self.assertTrue(response.data["username"].startswith("patient_"))

        patient = Patient.objects.get(
            user__email="newpatient@example.com"
        )

        self.assertEqual(patient.father_name, "Muhammad Ali")
        self.assertEqual(patient.user.role, User.Role.PATIENT)

    def test_receptionist_can_register_patient(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_doctor_cannot_register_patient(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patient_cannot_register_another_patient(self):
        self.client.force_authenticate(user=self.patient)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_register_patient(self):
        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_patient_password_is_hashed(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        user = User.objects.get(email="newpatient@example.com")

        self.assertNotEqual(
            user.password,
            self.patient_data["password"],
        )

        self.assertTrue(
            user.check_password(self.patient_data["password"])
        )

    def test_patient_username_is_generated_automatically(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.registration_url,
            self.patient_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["username"])

        self.assertTrue(
            User.objects.filter(
                username=response.data["username"],
                role=User.Role.PATIENT,
            ).exists()
        )


class PatientMedicalHistoryAPITests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="history_admin",
            password="SecurePass123!",
            role=User.Role.ADMIN,
        )

        self.doctor = User.objects.create_user(
            username="history_doctor",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.receptionist = User.objects.create_user(
            username="history_receptionist",
            password="SecurePass123!",
            role=User.Role.RECEPTIONIST,
        )

        self.patient_user = User.objects.create_user(
            username="history_patient",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.other_patient_user = User.objects.create_user(
            username="other_history_patient",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            father_name="Muhammad Ali",
            date_of_birth="2000-05-15",
            gender=Patient.Gender.MALE,
            blood_group="O+",
            phone="03001234567",
            address="Bahawalpur, Pakistan",
        )

        self.other_patient = Patient.objects.create(
            user=self.other_patient_user,
            father_name="Ali Ahmed",
            date_of_birth="1998-06-10",
            gender=Patient.Gender.MALE,
            blood_group="A+",
            phone="03009876543",
            address="Multan, Pakistan",
        )

        self.medical_history = MedicalHistory.objects.create(
            patient=self.patient,
            condition="Diabetes",
            description="Patient has a history of diabetes.",
            diagnosed_on="2022-05-10",
            recorded_by=self.doctor,
        )

        self.medical_history_url = (
            f"/api/patients/{self.patient.id}/medical-history/"
        )

        self.other_patient_history_url = (
            f"/api/patients/{self.other_patient.id}/medical-history/"
        )

        self.history_data = {
            "condition": "Hypertension",
            "description": "Patient has high blood pressure.",
            "diagnosed_on": "2024-03-15",
        }

    def test_admin_can_view_medical_history(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["condition"], "Diabetes")

    def test_doctor_can_view_medical_history(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_patient_can_view_own_medical_history(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_patient_cannot_view_another_patient_history(self):
        self.client.force_authenticate(user=self.other_patient_user)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_receptionist_cannot_view_medical_history(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_view_medical_history(self):
        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_add_medical_history(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(
            MedicalHistory.objects.filter(
                patient=self.patient,
                condition="Hypertension",
                recorded_by=self.admin,
            ).exists()
        )

    def test_doctor_can_add_medical_history(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.assertTrue(
            MedicalHistory.objects.filter(
                patient=self.patient,
                condition="Hypertension",
                recorded_by=self.doctor,
            ).exists()
        )

    def test_patient_cannot_add_medical_history(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_receptionist_cannot_add_medical_history(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_unauthenticated_user_cannot_add_medical_history(self):
        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
