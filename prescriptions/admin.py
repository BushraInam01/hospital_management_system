from django.contrib import admin

from .models import LabReport, Prescription, PrescriptionItem


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 0


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "patient",
        "doctor",
        "created_at",
    )
    search_fields = (
        "patient__user__username",
        "patient__user__first_name",
        "patient__user__last_name",
        "doctor__user__username",
    )
    list_filter = ("created_at",)
    inlines = [PrescriptionItemInline]


@admin.register(LabReport)
class LabReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "patient",
        "doctor",
        "test_name",
        "status",
        "created_at",
    )
    search_fields = (
        "patient__user__username",
        "doctor__user__username",
        "test_name",
    )
    list_filter = (
        "status",
        "created_at",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(PrescriptionItem)
class PrescriptionItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "prescription",
        "medicine_name",
        "dosage",
        "frequency",
        "duration",
    )
    search_fields = (
        "medicine_name",
        "prescription__patient__user__username",
    )
