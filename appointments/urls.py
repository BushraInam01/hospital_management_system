from django.urls import path

from .views import (
    AppointmentBookingView,
    AppointmentListCreateAPIView,
    AppointmentListView,
    AppointmentStatusAPIView,
    AppointmentStatusUpdateView,
)

urlpatterns = [
    # Frontend URLs
    path(
        "book/",
        AppointmentBookingView.as_view(),
        name="appointment-book",
    ),
    path(
        "",
        AppointmentListView.as_view(),
        name="appointment-list",
    ),
    path(
        "<int:pk>/status/",
        AppointmentStatusUpdateView.as_view(),
        name="appointment-status-update",
    ),

    # DRF API
    path(
        "api/",
        AppointmentListCreateAPIView.as_view(),
        name="appointment-list-create-api",
    ),
    path(
        "api/<int:pk>/status/",
        AppointmentStatusAPIView.as_view(),
        name="appointment-status-api",
    ),
]