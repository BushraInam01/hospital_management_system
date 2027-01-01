from django.urls import path

from .views import (
    AppointmentBookingView,
    AppointmentListCreateAPIView,
    AppointmentListView,
)

urlpatterns = [
    # Frontend URLs
    path("book/", AppointmentBookingView.as_view(), name="appointment-book"),
    path("", AppointmentListView.as_view(), name="appointment-list"),

    # DRF API
    path("api/", AppointmentListCreateAPIView.as_view(), name="appointment-list-create-api"),
]
