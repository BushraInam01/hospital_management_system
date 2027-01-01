from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "appointment",
        "channel",
        "recipient",
        "scheduled_for",
        "status",
        "sent_at",
    )

    list_filter = ("channel", "status", "scheduled_for")

    search_fields = (
        "recipient",
        "message",
        "appointment__patient__user__username",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "sent_at",
    )
