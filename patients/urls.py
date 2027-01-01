from django.urls import path

from .views import (
    PatientMedicalHistoryAPIView,
    PatientRegistrationAPIView,
)

urlpatterns = [
    path("register/", PatientRegistrationAPIView.as_view(), name="patient-register-api"),
    path("<int:patient_id>/medical-history/", PatientMedicalHistoryAPIView.as_view(), name="patient-medical-history-api"),
]
