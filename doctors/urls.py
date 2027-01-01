from django.urls import path

from .views import (
    DoctorListCreateAPIView,
    DoctorListView,
    DoctorRegistrationView,
    DoctorScheduleListCreateAPIView,
    DoctorScheduleView,
)

urlpatterns = [
    path("", DoctorListView.as_view(), name="doctor-list"),
    path("register/", DoctorRegistrationView.as_view(), name="doctor-register"),
    path("schedule/", DoctorScheduleView.as_view(), name="doctor-schedule"),
    path("api/", DoctorListCreateAPIView.as_view(), name="doctor-list-create-api"),
    path(
        "schedules/api/",
        DoctorScheduleListCreateAPIView.as_view(),
        name="doctor-schedule-list-create-api",
    ),
]
