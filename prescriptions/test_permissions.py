from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient

from doctors.models import Doctor
from patients.models import Patient
from .models import LabReport, Prescription, PrescriptionItem


User = get_user_model()


class ReceptionistMedicalPrivacyTests(TestCase):

    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="privacy_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS, FCPS",
            experience_years=5,
            consultation_fee=Decimal("1500.00"),
            phone="03001234567",
        )

        self.patient_user = User.objects.create_user(
            username="privacy_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            father_name="Test Father",
            date_of_birth=date(1995, 5, 15),
            gender=Patient.Gender.MALE,
            blood_group=Patient.BloodGroup.O_POSITIVE,
            phone="03001234567",
            address="Bahawalpur",
        )

        self.receptionist = User.objects.create_user(
            username="privacy_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.admin = User.objects.create_user(
            username="privacy_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.prescription = Prescription.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            notes="Private prescription details",
        )

        PrescriptionItem.objects.create(
            prescription=self.prescription,
            medicine_name="Paracetamol",
            dosage="500mg",
            frequency="Twice daily",
            duration="5 days",
            instructions="After meals",
        )

        self.lab_report = LabReport.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            test_name="Confidential Blood Test",
            description="Private laboratory details",
        )

        self.api_client = APIClient()

    def test_receptionist_cannot_view_prescription_details(self):
        self.client.force_login(self.receptionist)

        response = self.client.get(reverse("prescription-list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Private prescription details")
        self.assertNotContains(response, "Paracetamol")

    def test_receptionist_cannot_view_lab_report_details(self):
        self.client.force_login(self.receptionist)

        response = self.client.get(reverse("lab-report-list"))

        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Confidential Blood Test")
        self.assertNotContains(response, "Private laboratory details")

    def test_receptionist_cannot_download_lab_report(self):
        self.client.force_login(self.receptionist)

        response = self.client.get(
            reverse(
                "lab-report-download",
                kwargs={"pk": self.lab_report.pk},
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_receptionist_prescription_api_returns_empty_list(self):
        self.api_client.force_authenticate(user=self.receptionist)

        response = self.api_client.get(
            reverse("prescription-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_receptionist_lab_report_api_returns_empty_list(self):
        self.api_client.force_authenticate(user=self.receptionist)

        response = self.api_client.get(
            reverse("lab-report-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_admin_can_still_view_prescription_api(self):
        self.api_client.force_authenticate(user=self.admin)

        response = self.api_client.get(
            reverse("prescription-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_admin_can_still_view_lab_report_api(self):
        self.api_client.force_authenticate(user=self.admin)

        response = self.api_client.get(
            reverse("lab-report-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
