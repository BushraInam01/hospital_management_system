import logging
from datetime import datetime, timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from appointments.models import Appointment

from .models import Notification


logger = logging.getLogger(__name__)


def schedule_appointment_reminders(appointment):
    if appointment.status == Appointment.Status.CANCELLED:
        return

    patient_user = appointment.patient.user

    appointment_datetime = timezone.make_aware(
        datetime.combine(
            appointment.appointment_date,
            appointment.start_time,
        ),
        timezone.get_current_timezone(),
    )

    scheduled_for = appointment_datetime - timedelta(hours=24)

    message = (
        f"Reminder: Your appointment with "
        f"{appointment.doctor.user.get_full_name() or appointment.doctor.user.username} "
        f"is scheduled for {appointment.appointment_date} "
        f"at {appointment.start_time.strftime('%I:%M %p')}."
    )

    if patient_user.email:
        Notification.objects.get_or_create(
            appointment=appointment,
            channel=Notification.Channel.EMAIL,
            defaults={
                "recipient": patient_user.email,
                "message": message,
                "scheduled_for": scheduled_for,
            },
        )

    if appointment.patient.phone:
        Notification.objects.get_or_create(
            appointment=appointment,
            channel=Notification.Channel.SMS,
            defaults={
                "recipient": appointment.patient.phone,
                "message": message,
                "scheduled_for": scheduled_for,
            },
        )


def send_notification(notification):
    if notification.channel == Notification.Channel.EMAIL:
        send_mail(
            subject="Hospital Appointment Reminder",
            message=notification.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[notification.recipient],
            fail_silently=False,
        )

    elif notification.channel == Notification.Channel.SMS:
        logger.info(
            "SMS reminder (development simulation) to %s: %s",
            notification.recipient,
            notification.message,
        )


def process_due_notifications():
    notifications = Notification.objects.filter(
        status=Notification.Status.PENDING,
        scheduled_for__lte=timezone.now(),
    ).exclude(
        appointment__status=Appointment.Status.CANCELLED
    ).order_by("scheduled_for")

    processed = 0

    for notification in notifications:
        try:
            send_notification(notification)

            notification.status = Notification.Status.SENT
            notification.sent_at = timezone.now()
            notification.error_message = ""

        except Exception as exc:
            notification.status = Notification.Status.FAILED
            notification.error_message = str(exc)

            logger.exception(
                "Notification delivery failed: %s",
                notification.pk,
            )

        notification.save(
            update_fields=[
                "status",
                "sent_at",
                "error_message",
                "updated_at",
            ]
        )

        processed += 1

    return processed