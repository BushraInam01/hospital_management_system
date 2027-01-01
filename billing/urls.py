from django.urls import path

from billing.views import (
    InvoiceCreateView,
    InvoiceListCreateAPIView,
    InvoiceListView,
    InvoicePDFView,
    InvoiceStatusAPIView,
    InvoiceStatusUpdateView,
)

urlpatterns = [
    path("", InvoiceListView.as_view(), name="invoice-list"),
    path("create/", InvoiceCreateView.as_view(), name="invoice-create"),
    path("<int:pk>/status/", InvoiceStatusUpdateView.as_view(), name="invoice-status-update"),
    path("<int:pk>/download/", InvoicePDFView.as_view(), name="invoice-download"),
    path("api/", InvoiceListCreateAPIView.as_view(), name="invoice-api"),
    path("api/<int:pk>/status/", InvoiceStatusAPIView.as_view(), name="invoice-status-api"),
]
