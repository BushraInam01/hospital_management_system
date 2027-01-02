from django.db.models.signals import post_save
from django.dispatch import receiver

from appointments.models import Appointment

from .models import Notification
from .services import schedule_appointment_reminders


@receiver(
    post_save,
    sender=Appointment,
    dispatch_uid="schedule_appointment_reminders",
)
def appointment_created(sender, instance, created, **kwargs):
    if created:
        schedule_appointment_reminders(instance)
        return

    if instance.status == Appointment.Status.CANCELLED:
        Notification.objects.filter(
            appointment=instance,
            status=Notification.Status.PENDING,
        ).update(
            status=Notification.Status.CANCELLED,
        )