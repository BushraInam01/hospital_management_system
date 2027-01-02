
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APITestCase

from accounts.models import CustomUser
from appointments.models import Appointment
from appointments.services import (
    book_appointment,
    update_appointment_status,
)
from doctors.models import Doctor, DoctorSchedule
from patients.models import Patient


class AppointmentTestDataMixin:

    def create_test_data(self):
        self.admin = CustomUser.objects.create_user(
            username="appointment_admin",
            password="TestPassword123!",
            role=CustomUser.Role.ADMIN,
        )

        self.doctor_user = CustomUser.objects.create_user(
            username="appointment_doctor",
            password="TestPassword123!",
            role=CustomUser.Role.DOCTOR,
        )

        self.patient_user = CustomUser.objects.create_user(
            username="appointment_patient",
            password="TestPassword123!",
            role=CustomUser.Role.PATIENT,
        )

        self.other_patient_user = CustomUser.objects.create_user(
            username="other_appointment_patient",
            password="TestPassword123!",
            role=CustomUser.Role.PATIENT,
        )

        self.receptionist = CustomUser.objects.create_user(
            username="appointment_receptionist",
            password="TestPassword123!",
            role=CustomUser.Role.RECEPTIONIST,
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            date_of_birth="2000-05-15",
            gender=Patient.Gender.MALE,
            phone="03001234567",
            address="Bahawalpur",
        )

        self.other_patient = Patient.objects.create(
            user=self.other_patient_user,
            date_of_birth="1999-06-20",
            gender=Patient.Gender.FEMALE,
            phone="03009876543",
            address="Bahawalpur",
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS, FCPS",
            experience_years=5,
            consultation_fee=2500,
            phone="03001112222",
        )

        today = timezone.localdate()
        days_until_monday = (0 - today.weekday()) % 7

        if days_until_monday == 0:
            days_until_monday = 7

        self.appointment_date = today + timedelta(
            days=days_until_monday
        )

        self.schedule = DoctorSchedule.objects.create(
            doctor=self.doctor,
            day_of_week=DoctorSchedule.WeekDay.MONDAY,
            start_time="09:00",
            end_time="13:00",
            is_available=True,
        )

        self.booking_data = {
            "patient": self.patient,
            "doctor": self.doctor,
            "appointment_date": self.appointment_date,
            "start_time": timezone.datetime.strptime(
                "10:00", "%H:%M"
            ).time(),
            "end_time": timezone.datetime.strptime(
                "10:30", "%H:%M"
            ).time(),
            "reason": "General checkup",
        }

    def book(self, created_by=None, **overrides):
        data = {
            **self.booking_data,
            **overrides,
        }

        return book_appointment(
            **data,
            created_by=created_by or self.patient_user,
        )


class AppointmentBookingServiceTests(
    AppointmentTestDataMixin,
    TestCase,
):

    def setUp(self):
        self.create_test_data()

    def test_patient_can_book_own_appointment(self):
        appointment = self.book()

        self.assertEqual(appointment.patient, self.patient)
        self.assertEqual(appointment.doctor, self.doctor)
        self.assertEqual(
            appointment.status,
            Appointment.Status.PENDING,
        )

    def test_admin_can_book_appointment(self):
        appointment = self.book(created_by=self.admin)

        self.assertEqual(
            appointment.status,
            Appointment.Status.PENDING,
        )

    def test_receptionist_can_book_appointment(self):
        appointment = self.book(created_by=self.receptionist)

        self.assertEqual(appointment.patient, self.patient)

    def test_doctor_cannot_book_appointment(self):
        with self.assertRaises(PermissionDenied):
            self.book(created_by=self.doctor_user)

    def test_patient_cannot_book_for_another_patient(self):
        with self.assertRaises(PermissionDenied):
            self.book(
                patient=self.other_patient,
                created_by=self.patient_user,
            )

    def test_past_appointment_date_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.book(
                appointment_date=timezone.localdate() - timedelta(days=1)
            )

    def test_end_time_must_be_later_than_start_time(self):
        with self.assertRaises(ValidationError):
            self.book(
                start_time=timezone.datetime.strptime(
                    "11:00", "%H:%M"
                ).time(),
                end_time=timezone.datetime.strptime(
                    "10:00", "%H:%M"
                ).time(),
            )

    def test_appointment_outside_doctor_schedule_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.book(
                start_time=timezone.datetime.strptime(
                    "13:00", "%H:%M"
                ).time(),
                end_time=timezone.datetime.strptime(
                    "13:30", "%H:%M"
                ).time(),
            )

    def test_unavailable_doctor_schedule_is_rejected(self):
        self.schedule.is_available = False
        self.schedule.save()

        with self.assertRaises(ValidationError):
            self.book()

    def test_overlapping_appointment_is_rejected(self):
        self.book()

        with self.assertRaises(ValidationError):
            self.book(
                start_time=timezone.datetime.strptime(
                    "10:15", "%H:%M"
                ).time(),
                end_time=timezone.datetime.strptime(
                    "10:45", "%H:%M"
                ).time(),
            )

    def test_non_overlapping_appointment_is_allowed(self):
        self.book()

        appointment = self.book(
            start_time=timezone.datetime.strptime(
                "10:30", "%H:%M"
            ).time(),
            end_time=timezone.datetime.strptime(
                "11:00", "%H:%M"
            ).time(),
        )

        self.assertIsNotNone(appointment.pk)

    def test_cancelled_appointment_does_not_block_time_slot(self):
        appointment = self.book()
        appointment.status = Appointment.Status.CANCELLED
        appointment.save()

        new_appointment = self.book()

        self.assertIsNotNone(new_appointment.pk)


class AppointmentStatusServiceTests(
    AppointmentTestDataMixin,
    TestCase,
):

    def setUp(self):
        self.create_test_data()
        self.appointment = self.book()

    def update_status(self, new_status, updated_by=None):
        return update_appointment_status(
            appointment=self.appointment,
            status=new_status,
            updated_by=updated_by or self.admin,
        )

    def test_admin_can_confirm_pending_appointment(self):
        appointment = self.update_status(
            Appointment.Status.CONFIRMED,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.CONFIRMED,
        )

    def test_admin_can_cancel_pending_appointment(self):
        appointment = self.update_status(
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.CANCELLED,
        )

    def test_admin_can_complete_confirmed_appointment(self):
        self.update_status(Appointment.Status.CONFIRMED)

        appointment = self.update_status(
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.COMPLETED,
        )

    def test_receptionist_can_confirm_appointment(self):
        appointment = self.update_status(
            Appointment.Status.CONFIRMED,
            updated_by=self.receptionist,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.CONFIRMED,
        )

    def test_receptionist_can_cancel_appointment(self):
        appointment = self.update_status(
            Appointment.Status.CANCELLED,
            updated_by=self.receptionist,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.CANCELLED,
        )

    def test_receptionist_cannot_complete_appointment(self):
        self.update_status(Appointment.Status.CONFIRMED)

        with self.assertRaises(PermissionDenied):
            self.update_status(
                Appointment.Status.COMPLETED,
                updated_by=self.receptionist,
            )

    def test_doctor_can_complete_own_confirmed_appointment(self):
        self.update_status(Appointment.Status.CONFIRMED)

        appointment = self.update_status(
            Appointment.Status.COMPLETED,
            updated_by=self.doctor_user,
        )

        self.assertEqual(
            appointment.status,
            Appointment.Status.COMPLETED,
        )

    def test_doctor_cannot_confirm_appointment(self):
        with self.assertRaises(PermissionDenied):
            self.update_status(
                Appointment.Status.CONFIRMED,
                updated_by=self.doctor_user,
            )

    def test_doctor_cannot_update_another_doctors_appointment(self):
        other_doctor_user = CustomUser.objects.create_user(
            username="other_appointment_doctor",
            password="TestPassword123!",
            role=CustomUser.Role.DOCTOR,
        )

        self.update_status(Appointment.Status.CONFIRMED)

        with self.assertRaises(PermissionDenied):
            self.update_status(
                Appointment.Status.COMPLETED,
                updated_by=other_doctor_user,
            )

    def test_patient_cannot_change_appointment_status(self):
        with self.assertRaises(PermissionDenied):
            self.update_status(
                Appointment.Status.CANCELLED,
                updated_by=self.patient_user,
            )

    def test_completed_appointment_cannot_be_changed(self):
        self.update_status(Appointment.Status.CONFIRMED)
        self.update_status(Appointment.Status.COMPLETED)

        with self.assertRaises(ValidationError):
            self.update_status(Appointment.Status.CANCELLED)

    def test_cancelled_appointment_cannot_be_changed(self):
        self.update_status(Appointment.Status.CANCELLED)

        with self.assertRaises(ValidationError):
            self.update_status(Appointment.Status.CONFIRMED)

    def test_pending_appointment_cannot_be_completed_directly(self):
        with self.assertRaises(ValidationError):
            self.update_status(
                Appointment.Status.COMPLETED,
                updated_by=self.doctor_user,
            )

    def test_invalid_status_is_rejected(self):
        with self.assertRaises(ValidationError):
            self.update_status("INVALID")

    def test_appointment_cannot_be_confirmed_twice(self):
        self.update_status(Appointment.Status.CONFIRMED)

        with self.assertRaises(ValidationError):
            self.update_status(Appointment.Status.CONFIRMED)


class AppointmentFrontendViewTests(
    AppointmentTestDataMixin,
    TestCase,
):

    def setUp(self):
        self.create_test_data()

        self.booking_url = reverse("appointment-book")
        self.list_url = reverse("appointment-list")

    def test_authenticated_user_can_view_appointment_list(self):
        self.client.force_login(self.admin)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

    def test_patient_can_view_own_appointment_list(self):
        self.client.force_login(self.patient_user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)

    def test_patient_can_book_own_appointment(self):
        self.client.force_login(self.patient_user)

        response = self.client.post(
            self.booking_url,
            {
                "patient": self.patient.pk,
                "doctor": self.doctor.pk,
                "appointment_date": self.appointment_date,
                "start_time": "10:00",
                "end_time": "10:30",
                "reason": "General checkup",
            },
        )

        self.assertRedirects(response, self.list_url)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_patient_cannot_book_for_another_patient(self):
        self.client.force_login(self.patient_user)

        response = self.client.post(
            self.booking_url,
            {
                "patient": self.other_patient.pk,
                "doctor": self.doctor.pk,
                "appointment_date": self.appointment_date,
                "start_time": "10:00",
                "end_time": "10:30",
                "reason": "General checkup",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_doctor_cannot_access_booking_page(self):
        self.client.force_login(self.doctor_user)

        response = self.client.get(self.booking_url)

        self.assertEqual(response.status_code, 403)


class AppointmentAPITests(
    AppointmentTestDataMixin,
    APITestCase,
):

    def setUp(self):
        self.create_test_data()

        self.url = reverse("appointment-list-create-api")
        self.status_url_name = "appointment-status-api"

        self.api_data = {
            "patient": self.patient.pk,
            "doctor": self.doctor.pk,
            "appointment_date": str(self.appointment_date),
            "start_time": "10:00:00",
            "end_time": "10:30:00",
            "reason": "General checkup",
        }

    def get_status_url(self, appointment):
        return reverse(
            self.status_url_name,
            kwargs={"pk": appointment.pk},
        )

    def patch_status(self, appointment, user, new_status):
        self.client.force_authenticate(user=user)

        return self.client.patch(
            self.get_status_url(appointment),
            {"status": new_status},
            format="json",
        )

    def test_admin_can_view_appointments(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_patient_can_view_appointments(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)

    def test_patient_sees_only_own_appointments(self):
        self.book(created_by=self.admin)
        self.client.force_authenticate(user=self.other_patient_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_doctor_sees_only_own_appointments(self):
        self.book()
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_admin_can_create_appointment_through_api(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.url,
            data=self.api_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Appointment.objects.count(), 1)

    def test_patient_can_create_own_appointment_through_api(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.post(
            self.url,
            data=self.api_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_patient_cannot_create_appointment_for_another_patient(self):
        self.client.force_authenticate(user=self.patient_user)

        invalid_data = {
            **self.api_data,
            "patient": self.other_patient.pk,
        }

        response = self.client.post(
            self.url,
            data=invalid_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Appointment.objects.count(), 0)

    def test_doctor_cannot_create_appointment_through_api(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            self.url,
            data=self.api_data,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_receptionist_can_create_appointment_through_api(self):
        self.client.force_authenticate(user=self.receptionist)

        response = self.client.post(
            self.url,
            data=self.api_data,
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_invalid_appointment_time_is_rejected_by_api(self):
        self.client.force_authenticate(user=self.admin)

        invalid_data = {
            **self.api_data,
            "start_time": "11:00:00",
            "end_time": "10:00:00",
        }

        response = self.client.post(
            self.url,
            data=invalid_data,
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_admin_can_confirm_appointment_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.admin,
            Appointment.Status.CONFIRMED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.CONFIRMED,
        )

    def test_admin_can_cancel_appointment_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.admin,
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.CANCELLED,
        )

    def test_admin_can_complete_confirmed_appointment_through_api(self):
        appointment = self.book()
        appointment.status = Appointment.Status.CONFIRMED
        appointment.save(update_fields=["status"])

        response = self.patch_status(
            appointment,
            self.admin,
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.COMPLETED,
        )

    def test_receptionist_can_confirm_appointment_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.receptionist,
            Appointment.Status.CONFIRMED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.CONFIRMED,
        )

    def test_receptionist_can_cancel_appointment_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.receptionist,
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.CANCELLED,
        )

    def test_receptionist_cannot_complete_appointment_through_api(self):
        appointment = self.book()
        appointment.status = Appointment.Status.CONFIRMED
        appointment.save(update_fields=["status"])

        response = self.patch_status(
            appointment,
            self.receptionist,
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(response.status_code, 403)

    def test_doctor_can_complete_own_confirmed_appointment_through_api(self):
        appointment = self.book()
        appointment.status = Appointment.Status.CONFIRMED
        appointment.save(update_fields=["status"])

        response = self.patch_status(
            appointment,
            self.doctor_user,
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["status"],
            Appointment.Status.COMPLETED,
        )

    def test_doctor_cannot_confirm_appointment_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.doctor_user,
            Appointment.Status.CONFIRMED,
        )

        self.assertEqual(response.status_code, 403)

    def test_doctor_cannot_update_another_doctors_appointment_through_api(self):
        appointment = self.book()

        other_doctor_user = CustomUser.objects.create_user(
            username="other_api_doctor",
            password="TestPassword123!",
            role=CustomUser.Role.DOCTOR,
        )

        other_doctor = Doctor.objects.create(
            user=other_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=3,
            consultation_fee=2000,
            phone="03002223333",
        )

        appointment.doctor = other_doctor
        appointment.save(update_fields=["doctor"])

        response = self.patch_status(
            appointment,
            self.doctor_user,
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(response.status_code, 404)

    def test_patient_cannot_change_own_appointment_status_through_api(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.patient_user,
            Appointment.Status.CANCELLED,
        )

        self.assertEqual(response.status_code, 403)

    def test_invalid_status_transition_returns_bad_request(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.admin,
            Appointment.Status.COMPLETED,
        )

        self.assertEqual(response.status_code, 400)

    def test_invalid_status_value_returns_bad_request(self):
        appointment = self.book()

        response = self.patch_status(
            appointment,
            self.admin,
            "INVALID",
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_status_returns_bad_request(self):
        appointment = self.book()
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            self.get_status_url(appointment),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_unauthenticated_user_cannot_update_appointment_status(self):
        appointment = self.book()

        response = self.client.patch(
            self.get_status_url(appointment),
            {"status": Appointment.Status.CONFIRMED},
            format="json",
        )

        self.assertIn(response.status_code, (401, 403))
