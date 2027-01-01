from django.contrib import admin
from .models import Doctor, DoctorSchedule


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "specialization",
        "qualification",
        "experience_years",
        "consultation_fee",
        "phone",
    )

    list_filter = ("specialization",)

    search_fields = (
        "user__first_name",
        "user__last_name",
        "user__username",
        "specialization",
        "qualification",
        "phone",
    )

    ordering = ("user__first_name",)


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "doctor",
        "day_of_week",
        "start_time",
        "end_time",
        "is_available",
    )

    list_filter = (
        "day_of_week",
        "is_available",
    )

    search_fields = (
        "doctor__user__first_name",
        "doctor__user__last_name",
        "doctor__user__username",
        "doctor__specialization",
    )

    ordering = ("doctor", "day_of_week")
