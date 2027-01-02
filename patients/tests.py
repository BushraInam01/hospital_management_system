
from datetime import date, time

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from appointments.models import Appointment
from doctors.models import Doctor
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

        self.other_doctor_user = User.objects.create_user(
            username="other_history_doctor",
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

        self.doctor_profile = Doctor.objects.create(
            user=self.doctor,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee="2500.00",
            phone="03001112222",
        )

        self.other_doctor_profile = Doctor.objects.create(
            user=self.other_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=4,
            consultation_fee="2000.00",
            phone="03003334444",
        )

        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor_profile,
            appointment_date=date(2027, 1, 5),
            start_time=time(10, 0),
            end_time=time(10, 30),
            status=Appointment.Status.CONFIRMED,
            reason="Regular checkup",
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

    def test_doctor_can_view_own_patient_medical_history(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_doctor_cannot_view_another_patient_medical_history(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.get(self.other_patient_history_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_other_doctor_cannot_view_patient_medical_history(self):
        self.client.force_authenticate(user=self.other_doctor_user)

        response = self.client.get(self.medical_history_url)

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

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

    def test_doctor_can_add_medical_history_for_own_patient(self):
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

    def test_doctor_cannot_add_medical_history_for_another_patient(self):
        self.client.force_authenticate(user=self.doctor)

        response = self.client.post(
            self.other_patient_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.assertFalse(
            MedicalHistory.objects.filter(
                patient=self.other_patient,
                condition="Hypertension",
            ).exists()
        )

    def test_other_doctor_cannot_add_medical_history_for_patient(self):
        self.client.force_authenticate(user=self.other_doctor_user)

        response = self.client.post(
            self.medical_history_url,
            self.history_data,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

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


class PatientMedicalHistoryFrontendTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="frontend_history_admin",
            password="SecurePass123!",
            role=User.Role.ADMIN,
        )

        self.doctor = User.objects.create_user(
            username="frontend_history_doctor",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.other_doctor_user = User.objects.create_user(
            username="frontend_other_doctor",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.receptionist = User.objects.create_user(
            username="frontend_history_receptionist",
            password="SecurePass123!",
            role=User.Role.RECEPTIONIST,
        )

        self.patient_user = User.objects.create_user(
            username="frontend_history_patient",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.other_patient_user = User.objects.create_user(
            username="frontend_other_patient",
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

        self.doctor_profile = Doctor.objects.create(
            user=self.doctor,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee="2500.00",
            phone="03001112222",
        )

        self.other_doctor_profile = Doctor.objects.create(
            user=self.other_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=4,
            consultation_fee="2000.00",
            phone="03003334444",
        )

        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor_profile,
            appointment_date=date(2027, 1, 5),
            start_time=time(10, 0),
            end_time=time(10, 30),
            status=Appointment.Status.CONFIRMED,
            reason="Regular checkup",
        )

        self.history = MedicalHistory.objects.create(
            patient=self.patient,
            condition="Diabetes",
            description="Patient has a history of diabetes.",
            diagnosed_on="2022-05-10",
            recorded_by=self.doctor,
        )

        self.history_url = reverse(
            "patient-medical-history",
            kwargs={"patient_id": self.patient.id},
        )

        self.other_patient_history_url = reverse(
            "patient-medical-history",
            kwargs={"patient_id": self.other_patient.id},
        )

        self.add_history_url = reverse(
            "patient-medical-history-add",
            kwargs={"patient_id": self.patient.id},
        )

        self.other_patient_add_history_url = reverse(
            "patient-medical-history-add",
            kwargs={"patient_id": self.other_patient.id},
        )

        self.history_data = {
            "condition": "Hypertension",
            "description": "Patient has high blood pressure.",
            "diagnosed_on": "2024-03-15",
        }

    def login_as(self, user):
        self.client.force_login(user)

    def test_admin_can_view_any_patient_history(self):
        self.login_as(self.admin)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Diabetes")

    def test_doctor_can_view_own_patient_history(self):
        self.login_as(self.doctor)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Diabetes")

    def test_doctor_cannot_view_another_patient_history(self):
        self.login_as(self.doctor)

        response = self.client.get(
            self.other_patient_history_url
        )

        self.assertEqual(response.status_code, 403)

    def test_other_doctor_cannot_view_patient_history(self):
        self.login_as(self.other_doctor_user)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 403)

    def test_patient_can_view_own_history(self):
        self.login_as(self.patient_user)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Diabetes")

    def test_patient_cannot_view_another_patient_history(self):
        self.login_as(self.other_patient_user)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_view_medical_history(self):
        self.login_as(self.receptionist)

        response = self.client.get(self.history_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_is_redirected_to_login(self):
        response = self.client.get(self.history_url)

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={self.history_url}",
        )

    def test_admin_can_open_add_history_page(self):
        self.login_as(self.admin)

        response = self.client.get(self.add_history_url)

        self.assertEqual(response.status_code, 200)

    def test_doctor_can_open_add_history_for_own_patient(self):
        self.login_as(self.doctor)

        response = self.client.get(self.add_history_url)

        self.assertEqual(response.status_code, 200)

    def test_doctor_cannot_open_add_history_for_another_patient(self):
        self.login_as(self.doctor)

        response = self.client.get(
            self.other_patient_add_history_url
        )

        self.assertEqual(response.status_code, 403)

    def test_other_doctor_cannot_open_add_history_page(self):
        self.login_as(self.other_doctor_user)

        response = self.client.get(self.add_history_url)

        self.assertEqual(response.status_code, 403)

    def test_doctor_can_add_history_for_own_patient(self):
        self.login_as(self.doctor)

        response = self.client.post(
            self.add_history_url,
            self.history_data,
        )

        self.assertRedirects(
            response,
            self.history_url,
        )

        self.assertTrue(
            MedicalHistory.objects.filter(
                patient=self.patient,
                condition="Hypertension",
                recorded_by=self.doctor,
            ).exists()
        )

    def test_doctor_cannot_add_history_for_another_patient(self):
        self.login_as(self.doctor)

        response = self.client.post(
            self.other_patient_add_history_url,
            self.history_data,
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            MedicalHistory.objects.filter(
                patient=self.other_patient,
                condition="Hypertension",
            ).exists()
        )

    def test_admin_can_add_history_for_any_patient(self):
        self.login_as(self.admin)

        response = self.client.post(
            self.add_history_url,
            self.history_data,
        )

        self.assertRedirects(
            response,
            self.history_url,
        )

        self.assertTrue(
            MedicalHistory.objects.filter(
                patient=self.patient,
                condition="Hypertension",
                recorded_by=self.admin,
            ).exists()
        )

    def test_patient_cannot_open_add_history_page(self):
        self.login_as(self.patient_user)

        response = self.client.get(self.add_history_url)

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_open_add_history_page(self):
        self.login_as(self.receptionist)

        response = self.client.get(self.add_history_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_is_redirected_from_add_history(self):
        response = self.client.get(self.add_history_url)

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={self.add_history_url}",
        )


class DoctorPatientListViewTests(TestCase):

    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="patient_list_doctor",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.other_doctor_user = User.objects.create_user(
            username="patient_list_other_doctor",
            password="SecurePass123!",
            role=User.Role.DOCTOR,
        )

        self.patient_user = User.objects.create_user(
            username="patient_list_patient",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.other_patient_user = User.objects.create_user(
            username="patient_list_other_patient",
            password="SecurePass123!",
            role=User.Role.PATIENT,
        )

        self.receptionist = User.objects.create_user(
            username="patient_list_receptionist",
            password="SecurePass123!",
            role=User.Role.RECEPTIONIST,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee="2500.00",
            phone="03001112222",
        )

        self.other_doctor = Doctor.objects.create(
            user=self.other_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=4,
            consultation_fee="2000.00",
            phone="03003334444",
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

        self.url = reverse("doctor-patient-list")

        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=date(2027, 1, 5),
            start_time=time(10, 0),
            end_time=time(10, 30),
            status=Appointment.Status.CONFIRMED,
            reason="Regular checkup",
        )

    def test_doctor_can_view_own_patient_list(self):
        self.client.login(
            username="patient_list_doctor",
            password="SecurePass123!",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "patient_list_patient")
        self.assertNotContains(response, "patient_list_other_patient")

    def test_duplicate_patient_is_displayed_only_once(self):
        self.client.login(
            username="patient_list_doctor",
            password="SecurePass123!",
        )

        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=date(2027, 1, 6),
            start_time=time(11, 0),
            end_time=time(11, 30),
            status=Appointment.Status.COMPLETED,
            reason="Follow-up",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["patients"].count(),
            1,
        )

    def test_cancelled_appointment_patient_is_not_displayed(self):
        self.client.login(
            username="patient_list_doctor",
            password="SecurePass123!",
        )

        self.appointment.status = Appointment.Status.CANCELLED
        self.appointment.save(update_fields=["status"])

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.context["patients"].count(),
            0,
        )

    def test_doctor_cannot_view_another_doctors_patient(self):
        Appointment.objects.create(
            patient=self.other_patient,
            doctor=self.other_doctor,
            appointment_date=date(2027, 1, 5),
            start_time=time(11, 0),
            end_time=time(11, 30),
            status=Appointment.Status.CONFIRMED,
            reason="Checkup",
        )

        self.client.login(
            username="patient_list_doctor",
            password="SecurePass123!",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "patient_list_other_patient")

    def test_patient_cannot_view_doctor_patient_list(self):
        self.client.login(
            username="patient_list_patient",
            password="SecurePass123!",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_view_doctor_patient_list(self):
        self.client.login(
            username="patient_list_receptionist",
            password="SecurePass123!",
        )

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={self.url}",
        )