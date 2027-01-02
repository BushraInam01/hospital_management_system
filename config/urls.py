"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

"""
URL configuration for config project.
"""

from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from accounts.views import DashboardView
from patients.doctor_views import DoctorPatientListView
from patients.views import (
    PatientMedicalHistoryCreateView,
    PatientMedicalHistoryListView,
    PatientRegistrationView,
)


urlpatterns = [
    path("admin/", admin.site.urls),

    # Authentication
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html"
        ),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page="login"),
        name="logout",
    ),

    # Frontend dashboard
    path(
        "dashboard/",
        DashboardView.as_view(),
        name="dashboard",
    ),

    # Patient frontend
    path(
        "patients/register/",
        PatientRegistrationView.as_view(),
        name="patient-register",
    ),
    path(
        "patients/my-patients/",
        DoctorPatientListView.as_view(),
        name="doctor-patient-list",
    ),
    path(
        "patients/<int:patient_id>/medical-history/",
        PatientMedicalHistoryListView.as_view(),
        name="patient-medical-history",
    ),
    path(
        "patients/<int:patient_id>/medical-history/add/",
        PatientMedicalHistoryCreateView.as_view(),
        name="patient-medical-history-add",
    ),

    # API URLs
    path("api/accounts/", include("accounts.urls")),
    path("api/patients/", include("patients.urls")),
    path("api-auth/", include("rest_framework.urls")),
    path("doctors/", include("doctors.urls")),
    path("appointments/", include("appointments.urls")),
    path("prescriptions/", include("prescriptions.urls")),
    path("billing/", include("billing.urls")),
]