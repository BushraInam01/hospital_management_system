from django.urls import path

from .views import (
    AdminDashboardAPIView,
    DoctorDashboardAPIView,
    PatientDashboardAPIView,
    ReceptionistDashboardAPIView,
)

urlpatterns = [
    path("admin-dashboard/", AdminDashboardAPIView.as_view(), name="admin-dashboard-api"),
    path("doctor-dashboard/", DoctorDashboardAPIView.as_view(), name="doctor-dashboard-api"),
    path("patient-dashboard/", PatientDashboardAPIView.as_view(), name="patient-dashboard-api"),
    path("receptionist-dashboard/", ReceptionistDashboardAPIView.as_view(), name="receptionist-dashboard-api"),
]
