from django.core.management.base import BaseCommand

from notifications.services import process_due_notifications


class Command(BaseCommand):
    help = "Send due hospital appointment reminders."

    def handle(self, *args, **options):
        processed = process_due_notifications()

        self.stdout.write(
            self.style.SUCCESS(
                f"Reminder processing completed. "
                f"{processed} notification(s) processed."
            )
        )
