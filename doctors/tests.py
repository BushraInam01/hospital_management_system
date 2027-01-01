from datetime import time

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APITestCase

from doctors.models import Doctor, DoctorSchedule
from doctors.services import create_doctor, create_doctor_schedule


User = get_user_model()


class DoctorCreationServiceTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin_test",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.doctor_user = User.objects.create_user(
            username="doctor_test",
            password="TestPassword123!",
            first_name="Ali",
            last_name="Ahmed",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="patient_test",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.doctor_data = {
            "specialization": "Cardiology",
            "qualification": "MBBS, FCPS",
            "experience_years": 5,
            "consultation_fee": "2500.00",
            "phone": "03001234567",
            "bio": "Experienced cardiologist.",
        }

    def test_admin_can_create_doctor_profile(self):
        doctor = create_doctor(
            user=self.doctor_user,
            doctor_data=self.doctor_data,
            created_by=self.admin,
        )

        self.assertIsInstance(doctor, Doctor)
        self.assertEqual(doctor.user, self.doctor_user)
        self.assertEqual(doctor.specialization, "Cardiology")

    def test_non_admin_cannot_create_doctor_profile(self):
        with self.assertRaises(PermissionDenied):
            create_doctor(
                user=self.doctor_user,
                doctor_data=self.doctor_data,
                created_by=self.patient,
            )

        self.assertFalse(
            Doctor.objects.filter(user=self.doctor_user).exists()
        )

    def test_unauthenticated_user_cannot_create_doctor_profile(self):
        with self.assertRaises(PermissionDenied):
            create_doctor(
                user=self.doctor_user,
                doctor_data=self.doctor_data,
                created_by=None,
            )

    def test_selected_user_must_have_doctor_role(self):
        with self.assertRaises(ValidationError):
            create_doctor(
                user=self.patient,
                doctor_data=self.doctor_data,
                created_by=self.admin,
            )

        self.assertFalse(
            Doctor.objects.filter(user=self.patient).exists()
        )

    def test_duplicate_doctor_profile_is_not_allowed(self):
        Doctor.objects.create(
            user=self.doctor_user,
            **self.doctor_data,
        )

        with self.assertRaises(ValidationError):
            create_doctor(
                user=self.doctor_user,
                doctor_data=self.doctor_data,
                created_by=self.admin,
            )

        self.assertEqual(
            Doctor.objects.filter(user=self.doctor_user).count(),
            1,
        )


class DoctorRegistrationViewTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="frontend_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.doctor_user = User.objects.create_user(
            username="frontend_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="frontend_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.receptionist = User.objects.create_user(
            username="frontend_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.url = reverse("doctor-register")

        self.form_data = {
            "user": self.doctor_user.pk,
            "specialization": "Cardiology",
            "qualification": "MBBS, FCPS",
            "experience_years": 5,
            "consultation_fee": "2500.00",
            "phone": "03001234567",
            "bio": "Experienced cardiologist.",
        }

    def test_admin_can_access_doctor_registration_page(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Doctor Registration")

    def test_admin_can_register_doctor_through_frontend(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.url,
            data=self.form_data,
            follow=True,
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            Doctor.objects.filter(user=self.doctor_user).exists()
        )

        self.assertContains(
            response,
            "Doctor profile for frontend_doctor created successfully.",
        )

    def test_patient_cannot_access_doctor_registration_page(self):
        self.client.force_login(self.patient)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_access_doctor_registration_page(self):
        self.client.force_login(self.receptionist)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_is_redirected_to_login(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)


class DoctorAPITests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="api_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.doctor_user = User.objects.create_user(
            username="api_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="api_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.receptionist = User.objects.create_user(
            username="api_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.url = reverse("doctor-list-create-api")

        self.doctor_data = {
            "user": self.doctor_user.pk,
            "specialization": "Cardiology",
            "qualification": "MBBS, FCPS",
            "experience_years": 5,
            "consultation_fee": "2500.00",
            "phone": "03001234567",
            "bio": "Experienced cardiologist.",
        }

        Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS, FCPS",
            experience_years=5,
            consultation_fee="2500.00",
            phone="03001234567",
            bio="Experienced cardiologist.",
        )

    def test_admin_can_view_doctor_list(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_doctor_can_view_doctor_list(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_patient_can_view_doctor_list(self):
        self.client.force_authenticate(user=self.patient)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_receptionist_can_view_doctor_list(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_user_cannot_view_doctor_list(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_doctor_through_api(self):
        new_doctor_user = User.objects.create_user(
            username="new_api_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.doctor_data["user"] = new_doctor_user.pk

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url,
            data=self.doctor_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            Doctor.objects.filter(user=new_doctor_user).exists()
        )

    def test_patient_cannot_create_doctor_through_api(self):
        self.client.force_authenticate(user=self.patient)

        response = self.client.post(
            self.url,
            data=self.doctor_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_doctor_cannot_create_doctor_through_api(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            self.url,
            data=self.doctor_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_create_doctor_through_api(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.post(
            self.url,
            data=self.doctor_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_create_doctor_through_api(self):
        response = self.client.post(
            self.url,
            data=self.doctor_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)


class DoctorScheduleServiceTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="schedule_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.doctor_user = User.objects.create_user(
            username="schedule_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="schedule_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.receptionist = User.objects.create_user(
            username="schedule_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS, FCPS",
            experience_years=5,
            consultation_fee=2500,
            phone="03001234567",
        )

        self.schedule_data = {
            "day_of_week": DoctorSchedule.WeekDay.MONDAY,
            "start_time": time(9, 0),
            "end_time": time(17, 0),
            "is_available": True,
        }

    def test_admin_can_create_doctor_schedule(self):
        schedule = create_doctor_schedule(
            doctor=self.doctor,
            schedule_data=self.schedule_data,
            created_by=self.admin,
        )

        self.assertEqual(schedule.doctor, self.doctor)
        self.assertEqual(schedule.day_of_week, "MON")
        self.assertEqual(schedule.start_time, time(9, 0))
        self.assertEqual(schedule.end_time, time(17, 0))
        self.assertTrue(schedule.is_available)

    def test_doctor_cannot_create_schedule(self):
        with self.assertRaises(PermissionDenied):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=self.schedule_data,
                created_by=self.doctor_user,
            )

    def test_patient_cannot_create_schedule(self):
        with self.assertRaises(PermissionDenied):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=self.schedule_data,
                created_by=self.patient,
            )

    def test_receptionist_cannot_create_schedule(self):
        with self.assertRaises(PermissionDenied):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=self.schedule_data,
                created_by=self.receptionist,
            )

    def test_unauthenticated_user_cannot_create_schedule(self):
        with self.assertRaises(PermissionDenied):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=self.schedule_data,
                created_by=None,
            )

    def test_end_time_must_be_later_than_start_time(self):
        invalid_data = {
            **self.schedule_data,
            "start_time": time(17, 0),
            "end_time": time(9, 0),
        }

        with self.assertRaises(ValidationError):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=invalid_data,
                created_by=self.admin,
            )

    def test_same_day_schedule_cannot_be_created_twice(self):
        create_doctor_schedule(
            doctor=self.doctor,
            schedule_data=self.schedule_data,
            created_by=self.admin,
        )

        with self.assertRaises(ValidationError):
            create_doctor_schedule(
                doctor=self.doctor,
                schedule_data=self.schedule_data,
                created_by=self.admin,
            )

    def test_doctor_can_have_different_weekday_schedules(self):
        create_doctor_schedule(
            doctor=self.doctor,
            schedule_data=self.schedule_data,
            created_by=self.admin,
        )

        another_day_data = {
            **self.schedule_data,
            "day_of_week": DoctorSchedule.WeekDay.TUESDAY,
        }

        schedule = create_doctor_schedule(
            doctor=self.doctor,
            schedule_data=another_day_data,
            created_by=self.admin,
        )

        self.assertEqual(
            DoctorSchedule.objects.filter(
                doctor=self.doctor
            ).count(),
            2,
        )

        self.assertEqual(schedule.day_of_week, "TUE")

    def test_admin_can_create_unavailable_schedule(self):
        unavailable_data = {
            **self.schedule_data,
            "is_available": False,
        }

        schedule = create_doctor_schedule(
            doctor=self.doctor,
            schedule_data=unavailable_data,
            created_by=self.admin,
        )

        self.assertFalse(schedule.is_available)


class DoctorScheduleAPITests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="schedule_api_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.doctor_user = User.objects.create_user(
            username="schedule_api_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.patient = User.objects.create_user(
            username="schedule_api_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.receptionist = User.objects.create_user(
            username="schedule_api_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS, FCPS",
            experience_years=5,
            consultation_fee=2500,
            phone="03001234567",
        )

        self.url = reverse("doctor-schedule-list-create-api")

        self.schedule_data = {
            "doctor": self.doctor.pk,
            "day_of_week": DoctorSchedule.WeekDay.MONDAY,
            "start_time": "09:00:00",
            "end_time": "17:00:00",
            "is_available": True,
        }

    def test_admin_can_view_schedule_list(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_doctor_can_view_schedule_list(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_patient_can_view_schedule_list(self):
        self.client.force_authenticate(user=self.patient)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_receptionist_can_view_schedule_list(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_unauthenticated_user_cannot_view_schedule_list(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 403)

    def test_admin_can_create_schedule_through_api(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

        self.assertTrue(
            DoctorSchedule.objects.filter(
                doctor=self.doctor,
                day_of_week=DoctorSchedule.WeekDay.MONDAY,
            ).exists()
        )

    def test_doctor_cannot_create_schedule_through_api(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_patient_cannot_create_schedule_through_api(self):
        self.client.force_authenticate(user=self.patient)

        response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_create_schedule_through_api(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_create_schedule(self):
        response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_schedule_time_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        invalid_data = {
            **self.schedule_data,
            "start_time": "17:00:00",
            "end_time": "09:00:00",
        }

        response = self.client.post(
            self.url,
            data=invalid_data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("end_time", response.data)

    def test_duplicate_weekday_schedule_is_rejected(self):
        self.client.force_authenticate(user=self.admin)

        first_response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(first_response.status_code, 201)

        second_response = self.client.post(
            self.url,
            data=self.schedule_data,
            format="json",
        )

        self.assertEqual(second_response.status_code, 400)

        self.assertEqual(
            DoctorSchedule.objects.filter(
                doctor=self.doctor,
                day_of_week=DoctorSchedule.WeekDay.MONDAY,
            ).count(),
            1,
        )
