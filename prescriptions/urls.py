from django.urls import path

from .views import (
    LabReportDownloadView,
    LabReportListCreateAPIView,
    LabReportListView,
    LabReportRequestView,
    LabReportUpdateView,
    PrescriptionCreateView,
    PrescriptionListCreateAPIView,
    PrescriptionListView,
    LabReportUpdateAPIView,
)

urlpatterns = [
    # Frontend URLs
    path("", PrescriptionListView.as_view(), name="prescription-list"),
    path("create/", PrescriptionCreateView.as_view(), name="prescription-create"),
    path("lab-reports/", LabReportListView.as_view(), name="lab-report-list"),
    path("lab-reports/request/", LabReportRequestView.as_view(), name="lab-report-request"),
    path("lab-reports/<int:pk>/update/", LabReportUpdateView.as_view(), name="lab-report-update"),
    path("lab-reports/<int:pk>/download/", LabReportDownloadView.as_view(), name="lab-report-download"),

    # DRF API URLs
    path("api/", PrescriptionListCreateAPIView.as_view(), name="prescription-list-create-api"),
    path("lab-reports/api/", LabReportListCreateAPIView.as_view(), name="lab-report-list-create-api"),
    path("lab-reports/api/<int:pk>/", LabReportUpdateAPIView.as_view(),name="lab-report-update-api"),
]
