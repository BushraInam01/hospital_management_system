from django.contrib import admin

from billing.models import Invoice


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = (
        "invoice_number",
        "patient",
        "doctor",
        "amount",
        "status",
        "issued_at",
    )
    list_filter = ("status", "issued_at")
    search_fields = (
        "invoice_number",
        "patient__user__username",
        "doctor__user__username",
    )
    readonly_fields = (
        "invoice_number",
        "appointment",
        "patient",
        "doctor",
        "amount",
        "issued_at",
        "updated_at",
    )
