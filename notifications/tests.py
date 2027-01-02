from datetime import date, time, timedelta
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from accounts.models import CustomUser
from appointments.models import Appointment
from doctors.models import Doctor
from notifications.models import Notification
from notifications.services import (
    process_due_notifications,
    schedule_appointment_reminders,
)
from patients.models import Patient


class NotificationSchedulingTests(TestCase):

    def setUp(self):
        self.patient_user = CustomUser.objects.create_user(
            username="notification_patient",
            email="patient@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.PATIENT,
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            date_of_birth=date(1995, 5, 10),
            gender=Patient.Gender.MALE,
            phone="03001234567",
            address="Bahawalpur",
        )

        self.doctor_user = CustomUser.objects.create_user(
            username="notification_doctor",
            email="doctor@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.DOCTOR,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee=2500,
            phone="03001112222",
        )

        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=timezone.localdate() + timedelta(days=3),
            start_time=time(10, 0),
            end_time=time(10, 30),
            reason="General checkup",
        )

    def test_appointment_creation_schedules_email_and_sms(self):
        notifications = Notification.objects.filter(
            appointment=self.appointment
        )

        self.assertEqual(notifications.count(), 2)

        self.assertTrue(
            notifications.filter(
                channel=Notification.Channel.EMAIL,
                recipient="patient@example.com",
            ).exists()
        )

        self.assertTrue(
            notifications.filter(
                channel=Notification.Channel.SMS,
                recipient="03001234567",
            ).exists()
        )

    def test_reminders_are_scheduled_24_hours_before_appointment(self):
        notification = Notification.objects.get(
            appointment=self.appointment,
            channel=Notification.Channel.EMAIL,
        )

        appointment_datetime = timezone.make_aware(
            timezone.datetime.combine(
                self.appointment.appointment_date,
                self.appointment.start_time,
            ),
            timezone.get_current_timezone(),
        )

        expected_time = appointment_datetime - timedelta(hours=24)

        self.assertEqual(notification.scheduled_for, expected_time)

    def test_duplicate_reminders_are_not_created(self):
        schedule_appointment_reminders(self.appointment)

        self.assertEqual(
            Notification.objects.filter(
                appointment=self.appointment
            ).count(),
            2,
        )

    def test_email_reminder_is_not_created_without_email(self):
        self.patient_user.email = ""
        self.patient_user.save(update_fields=["email"])

        second_appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=timezone.localdate() + timedelta(days=4),
            start_time=time(11, 0),
            end_time=time(11, 30),
            reason="Follow-up",
        )

        self.assertFalse(
            Notification.objects.filter(
                appointment=second_appointment,
                channel=Notification.Channel.EMAIL,
            ).exists()
        )

        self.assertTrue(
            Notification.objects.filter(
                appointment=second_appointment,
                channel=Notification.Channel.SMS,
            ).exists()
        )

    def test_cancelled_appointment_does_not_create_reminders(self):
        cancelled_appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=timezone.localdate() + timedelta(days=5),
            start_time=time(12, 0),
            end_time=time(12, 30),
            reason="Cancelled appointment",
            status=Appointment.Status.CANCELLED,
        )

        self.assertFalse(
            Notification.objects.filter(
                appointment=cancelled_appointment
            ).exists()
        )

    def test_cancelling_appointment_cancels_pending_reminders(self):
        self.appointment.status = Appointment.Status.CANCELLED
        self.appointment.save(update_fields=["status"])

        notifications = Notification.objects.filter(
            appointment=self.appointment
        )

        self.assertEqual(notifications.count(), 2)

        self.assertFalse(
            notifications.exclude(
                status=Notification.Status.CANCELLED
            ).exists()
        )


class NotificationDeliveryTests(TestCase):

    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username="delivery_patient",
            email="delivery@example.com",
            password="TestPassword123!",
            role=CustomUser.Role.PATIENT,
        )

        self.patient = Patient.objects.create(
            user=self.user,
            date_of_birth=date(1995, 5, 10),
            gender=Patient.Gender.MALE,
            phone="03001234567",
            address="Bahawalpur",
        )

        self.doctor_user = CustomUser.objects.create_user(
            username="delivery_doctor",
            password="TestPassword123!",
            role=CustomUser.Role.DOCTOR,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee=2500,
            phone="03001112222",
        )

        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=timezone.localdate() + timedelta(days=3),
            start_time=time(10, 0),
            end_time=time(10, 30),
            reason="General checkup",
        )

    def test_due_email_notification_is_sent(self):
        notification = Notification.objects.get(
            appointment=self.appointment,
            channel=Notification.Channel.EMAIL,
        )

        notification.scheduled_for = timezone.now() - timedelta(minutes=1)
        notification.save(update_fields=["scheduled_for"])

        processed = process_due_notifications()

        notification.refresh_from_db()

        self.assertEqual(processed, 1)
        self.assertEqual(notification.status, Notification.Status.SENT)
        self.assertIsNotNone(notification.sent_at)

    @patch("notifications.services.logger.info")
    def test_due_sms_notification_is_processed(self, mock_logger):
        notification = Notification.objects.get(
            appointment=self.appointment,
            channel=Notification.Channel.SMS,
        )

        notification.scheduled_for = timezone.now() - timedelta(minutes=1)
        notification.save(update_fields=["scheduled_for"])

        process_due_notifications()

        notification.refresh_from_db()

        self.assertEqual(notification.status, Notification.Status.SENT)
        mock_logger.assert_called_once()

    def test_future_notifications_are_not_processed(self):
        notification = Notification.objects.get(
            appointment=self.appointment,
            channel=Notification.Channel.EMAIL,
        )

        notification.scheduled_for = timezone.now() + timedelta(days=1)
        notification.save(update_fields=["scheduled_for"])

        process_due_notifications()

        notification.refresh_from_db()

        self.assertEqual(
            notification.status,
            Notification.Status.PENDING,
        )

    @patch(
        "notifications.services.send_mail",
        side_effect=Exception("Email server unavailable"),
    )
    def test_failed_email_notification_is_marked_failed(self, mock_send):
        notification = Notification.objects.get(
            appointment=self.appointment,
            channel=Notification.Channel.EMAIL,
        )

        notification.scheduled_for = timezone.now() - timedelta(minutes=1)
        notification.save(update_fields=["scheduled_for"])

        process_due_notifications()

        notification.refresh_from_db()

        self.assertEqual(
            notification.status,
            Notification.Status.FAILED,
        )

        self.assertIn(
            "Email server unavailable",
            notification.error_message,
        )

    @patch("notifications.services.send_notification")
    def test_cancelled_appointment_reminders_are_not_sent(
        self,
        mock_send,
    ):
        notifications = Notification.objects.filter(
            appointment=self.appointment
        )

        notifications.update(
            scheduled_for=timezone.now() - timedelta(minutes=1)
        )

        self.appointment.status = Appointment.Status.CANCELLED
        self.appointment.save(update_fields=["status"])

        processed = process_due_notifications()

        self.assertEqual(processed, 0)
        mock_send.assert_not_called()

        self.assertFalse(
            notifications.exclude(
                status=Notification.Status.CANCELLED
            ).exists()
        )