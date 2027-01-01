from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APIClient

from doctors.models import Doctor
from patients.models import Patient

from .models import LabReport, Prescription, PrescriptionItem
from .services import (
    create_lab_report,
    create_prescription,
    update_lab_report,
)
from .validators import validate_lab_report_file

User = get_user_model()


class PrescriptionServiceTests(TestCase):

    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="doctor_service",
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
            username="patient_service",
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

    def test_doctor_can_create_prescription(self):
        prescription = create_prescription(
            patient=self.patient,
            items=[
                {
                    "medicine_name": "Paracetamol",
                    "dosage": "500mg",
                    "frequency": "Twice daily",
                    "duration": "5 days",
                    "instructions": "After meals",
                }
            ],
            notes="Take medicines regularly.",
            created_by=self.doctor_user,
        )

        self.assertIsInstance(prescription, Prescription)
        self.assertEqual(prescription.doctor, self.doctor)
        self.assertEqual(prescription.patient, self.patient)
        self.assertEqual(prescription.items.count(), 1)

    def test_prescription_requires_at_least_one_medicine(self):
        with self.assertRaises(ValidationError):
            create_prescription(
                patient=self.patient,
                items=[],
                notes="",
                created_by=self.doctor_user,
            )

        self.assertEqual(Prescription.objects.count(), 0)

    def test_non_doctor_cannot_create_prescription(self):
        with self.assertRaises(PermissionDenied):
            create_prescription(
                patient=self.patient,
                items=[
                    {
                        "medicine_name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Daily",
                        "duration": "3 days",
                        "instructions": "",
                    }
                ],
                notes="",
                created_by=self.patient_user,
            )

        self.assertEqual(Prescription.objects.count(), 0)

    def test_doctor_without_profile_cannot_create_prescription(self):
        doctor_without_profile = User.objects.create_user(
            username="doctor_without_profile",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        with self.assertRaises(ValidationError):
            create_prescription(
                patient=self.patient,
                items=[
                    {
                        "medicine_name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Daily",
                        "duration": "3 days",
                        "instructions": "",
                    }
                ],
                notes="",
                created_by=doctor_without_profile,
            )

        self.assertEqual(Prescription.objects.count(), 0)


class LabReportServiceTests(TestCase):

    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="lab_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Pathology",
            qualification="MBBS",
            experience_years=4,
            consultation_fee=Decimal("1000.00"),
            phone="03001234567",
        )

        self.patient_user = User.objects.create_user(
            username="lab_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            father_name="Test Father",
            date_of_birth=date(1990, 1, 10),
            gender=Patient.Gender.MALE,
            blood_group=Patient.BloodGroup.A_POSITIVE,
            phone="03001234567",
            address="Bahawalpur",
        )

    def create_report(self):
        return create_lab_report(
            patient=self.patient,
            test_name="Blood Test",
            description="Routine blood examination",
            created_by=self.doctor_user,
        )

    def test_doctor_can_create_lab_report(self):
        report = self.create_report()

        self.assertIsInstance(report, LabReport)
        self.assertEqual(report.doctor, self.doctor)
        self.assertEqual(report.patient, self.patient)
        self.assertEqual(report.status, LabReport.Status.PENDING)

    def test_non_doctor_cannot_create_lab_report(self):
        with self.assertRaises(PermissionDenied):
            create_lab_report(
                patient=self.patient,
                test_name="Blood Test",
                description="Routine test",
                created_by=self.patient_user,
            )

        self.assertEqual(LabReport.objects.count(), 0)

    def test_doctor_can_update_own_lab_report(self):
        report = self.create_report()

        updated_report = update_lab_report(
            lab_report=report,
            result="Normal",
            report_file=None,
            status=LabReport.Status.COMPLETED,
            updated_by=self.doctor_user,
        )

        self.assertEqual(updated_report.result, "Normal")
        self.assertEqual(
            updated_report.status,
            LabReport.Status.COMPLETED,
        )

    def test_doctor_cannot_update_another_doctors_report(self):
        report = self.create_report()

        another_doctor_user = User.objects.create_user(
            username="another_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        Doctor.objects.create(
            user=another_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=3,
            consultation_fee=Decimal("1200.00"),
            phone="03009876543",
        )

        with self.assertRaises(PermissionDenied):
            update_lab_report(
                lab_report=report,
                result="Updated result",
                report_file=None,
                status=LabReport.Status.COMPLETED,
                updated_by=another_doctor_user,
            )

    def test_patient_cannot_update_lab_report(self):
        report = self.create_report()

        with self.assertRaises(PermissionDenied):
            update_lab_report(
                lab_report=report,
                result="Unauthorized update",
                report_file=None,
                status=LabReport.Status.COMPLETED,
                updated_by=self.patient_user,
            )

    def test_invalid_lab_report_status_is_rejected(self):
        report = self.create_report()

        with self.assertRaises(ValidationError):
            update_lab_report(
                lab_report=report,
                result="Test result",
                report_file=None,
                status="INVALID",
                updated_by=self.doctor_user,
            )

    def test_admin_can_update_lab_report(self):
        report = self.create_report()

        admin_user = User.objects.create_user(
            username="lab_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        updated_report = update_lab_report(
            lab_report=report,
            result="Verified result",
            report_file=None,
            status=LabReport.Status.COMPLETED,
            updated_by=admin_user,
        )

        self.assertEqual(updated_report.result, "Verified result")


class LabReportFileValidatorTests(TestCase):

    def test_valid_pdf_file_is_accepted(self):
        uploaded_file = SimpleUploadedFile(
            "report.pdf",
            b"%PDF-1.4\nTest PDF content",
            content_type="application/pdf",
        )

        validate_lab_report_file(uploaded_file)

    def test_invalid_file_extension_is_rejected(self):
        uploaded_file = SimpleUploadedFile(
            "report.txt",
            b"Some text content",
            content_type="text/plain",
        )

        with self.assertRaises(ValidationError):
            validate_lab_report_file(uploaded_file)

    def test_file_with_wrong_signature_is_rejected(self):
        uploaded_file = SimpleUploadedFile(
            "report.pdf",
            b"This is not a PDF file",
            content_type="application/pdf",
        )

        with self.assertRaises(ValidationError):
            validate_lab_report_file(uploaded_file)

    def test_file_larger_than_five_mb_is_rejected(self):
        uploaded_file = SimpleUploadedFile(
            "large.pdf",
            b"%PDF-" + (b"A" * (5 * 1024 * 1024)),
            content_type="application/pdf",
        )

        with self.assertRaises(ValidationError):
            validate_lab_report_file(uploaded_file)


class PrescriptionFrontendViewTests(TestCase):

    def setUp(self):
        self.doctor_user = User.objects.create_user(
            username="frontend_doctor",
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
            username="frontend_patient",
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
            username="frontend_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

        self.admin = User.objects.create_user(
            username="frontend_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

    def create_prescription(self):
        prescription = Prescription.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            notes="Frontend test prescription",
        )

        PrescriptionItem.objects.create(
            prescription=prescription,
            medicine_name="Paracetamol",
            dosage="500mg",
            frequency="Twice daily",
            duration="5 days",
            instructions="After meals",
        )

        return prescription

    def create_lab_report(self):
        return LabReport.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            test_name="Blood Test",
            description="Routine examination",
        )

    def test_doctor_can_access_prescription_list(self):
        self.client.force_login(self.doctor_user)

        response = self.client.get(
            reverse("prescription-list")
        )

        self.assertEqual(response.status_code, 200)

    def test_patient_can_access_own_prescriptions(self):
        prescription = self.create_prescription()
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse("prescription-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"Prescription #{prescription.pk}")

    def test_doctor_can_access_prescription_creation_page(self):
        self.client.force_login(self.doctor_user)

        response = self.client.get(
            reverse("prescription-create")
        )

        self.assertEqual(response.status_code, 200)

    def test_patient_cannot_access_prescription_creation_page(self):
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse("prescription-create")
        )

        self.assertEqual(response.status_code, 403)

    def test_doctor_can_access_lab_report_request_page(self):
        self.client.force_login(self.doctor_user)

        response = self.client.get(
            reverse("lab-report-request")
        )

        self.assertEqual(response.status_code, 200)

    def test_receptionist_cannot_request_lab_report(self):
        self.client.force_login(self.receptionist)

        response = self.client.get(
            reverse("lab-report-request")
        )

        self.assertEqual(response.status_code, 403)

    def test_patient_can_view_own_lab_reports(self):
        report = self.create_lab_report()
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse("lab-report-list")
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, report.test_name)

    def test_doctor_can_access_own_lab_report_update_page(self):
        report = self.create_lab_report()
        self.client.force_login(self.doctor_user)

        response = self.client.get(
            reverse(
                "lab-report-update",
                kwargs={"pk": report.pk},
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_patient_cannot_update_lab_report(self):
        report = self.create_lab_report()
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse(
                "lab-report-update",
                kwargs={"pk": report.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_update_lab_report(self):
        report = self.create_lab_report()
        self.client.force_login(self.receptionist)

        response = self.client.get(
            reverse(
                "lab-report-update",
                kwargs={"pk": report.pk},
            )
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_lab_report_update_page(self):
        report = self.create_lab_report()
        self.client.force_login(self.admin)

        response = self.client.get(
            reverse(
                "lab-report-update",
                kwargs={"pk": report.pk},
            )
        )

        self.assertEqual(response.status_code, 200)



class PrescriptionAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.doctor_user = User.objects.create_user(
            username="api_doctor",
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
            username="api_patient",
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

        self.admin = User.objects.create_user(
            username="api_admin",
            password="TestPassword123!",
            role=User.Role.ADMIN,
        )

        self.receptionist = User.objects.create_user(
            username="api_receptionist",
            password="TestPassword123!",
            role=User.Role.RECEPTIONIST,
        )

    def create_prescription(self, patient=None):
        prescription = Prescription.objects.create(
            patient=patient or self.patient,
            doctor=self.doctor,
            notes="API test prescription",
        )

        PrescriptionItem.objects.create(
            prescription=prescription,
            medicine_name="Paracetamol",
            dosage="500mg",
            frequency="Twice daily",
            duration="5 days",
            instructions="After meals",
        )

        return prescription

    def create_lab_report(self, doctor=None):
        return LabReport.objects.create(
            patient=self.patient,
            doctor=doctor or self.doctor,
            test_name="Blood Test",
            description="Routine examination",
        )

    def test_doctor_can_create_prescription(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            reverse("prescription-list-create-api"),
            {
                "patient": self.patient.pk,
                "notes": "Take medicines regularly.",
                "items": [
                    {
                        "medicine_name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Twice daily",
                        "duration": "5 days",
                        "instructions": "After meals",
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Prescription.objects.count(), 1)
        self.assertEqual(PrescriptionItem.objects.count(), 1)

    def test_patient_cannot_create_prescription(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.post(
            reverse("prescription-list-create-api"),
            {
                "patient": self.patient.pk,
                "notes": "",
                "items": [
                    {
                        "medicine_name": "Paracetamol",
                        "dosage": "500mg",
                        "frequency": "Daily",
                        "duration": "3 days",
                        "instructions": "",
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_prescription_requires_at_least_one_medicine(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            reverse("prescription-list-create-api"),
            {
                "patient": self.patient.pk,
                "notes": "",
                "items": [],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_patient_can_only_see_own_prescriptions(self):
        self.create_prescription()

        another_user = User.objects.create_user(
            username="another_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        another_patient = Patient.objects.create(
            user=another_user,
            father_name="Another Father",
            date_of_birth=date(1992, 3, 10),
            gender=Patient.Gender.FEMALE,
            blood_group=Patient.BloodGroup.A_POSITIVE,
            phone="03001112223",
            address="Lahore",
        )

        self.create_prescription(patient=another_patient)

        self.client.force_authenticate(user=self.patient_user)

        response = self.client.get(
            reverse("prescription-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_doctor_can_create_lab_report(self):
        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.post(
            reverse("lab-report-list-create-api"),
            {
                "patient": self.patient.pk,
                "test_name": "CBC",
                "description": "Complete blood count",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(LabReport.objects.count(), 1)
        self.assertEqual(
            LabReport.objects.first().status,
            LabReport.Status.PENDING,
        )

    def test_patient_cannot_create_lab_report(self):
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.post(
            reverse("lab-report-list-create-api"),
            {
                "patient": self.patient.pk,
                "test_name": "CBC",
                "description": "Routine test",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_patient_can_only_see_own_lab_reports(self):
        self.create_lab_report()

        another_user = User.objects.create_user(
            username="another_lab_patient",
            password="TestPassword123!",
            role=User.Role.PATIENT,
        )

        another_patient = Patient.objects.create(
            user=another_user,
            father_name="Another Father",
            date_of_birth=date(1992, 3, 10),
            gender=Patient.Gender.FEMALE,
            blood_group=Patient.BloodGroup.A_POSITIVE,
            phone="03001112223",
            address="Lahore",
        )

        LabReport.objects.create(
            patient=another_patient,
            doctor=self.doctor,
            test_name="X-Ray",
            description="Chest X-Ray",
        )

        self.client.force_authenticate(user=self.patient_user)

        response = self.client.get(
            reverse("lab-report-list-create-api")
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["test_name"], "Blood Test")

    def test_doctor_can_update_own_lab_report(self):
        report = self.create_lab_report()

        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.patch(
            reverse(
                "lab-report-update-api",
                kwargs={"pk": report.pk},
            ),
            {
                "result": "Normal",
                "status": LabReport.Status.COMPLETED,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        report.refresh_from_db()
        self.assertEqual(report.result, "Normal")
        self.assertEqual(
            report.status,
            LabReport.Status.COMPLETED,
        )

    def test_admin_can_update_lab_report(self):
        report = self.create_lab_report()

        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse(
                "lab-report-update-api",
                kwargs={"pk": report.pk},
            ),
            {"result": "Verified by Admin"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        report.refresh_from_db()
        self.assertEqual(report.result, "Verified by Admin")

    def test_patient_cannot_update_lab_report(self):
        report = self.create_lab_report()

        self.client.force_authenticate(user=self.patient_user)

        response = self.client.patch(
            reverse(
                "lab-report-update-api",
                kwargs={"pk": report.pk},
            ),
            {"result": "Unauthorized"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_receptionist_cannot_update_lab_report(self):
        report = self.create_lab_report()

        self.client.force_authenticate(user=self.receptionist)

        response = self.client.patch(
            reverse(
                "lab-report-update-api",
                kwargs={"pk": report.pk},
            ),
            {"result": "Unauthorized"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_doctor_cannot_update_another_doctors_report(self):
        another_doctor_user = User.objects.create_user(
            username="api_another_doctor",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        another_doctor = Doctor.objects.create(
            user=another_doctor_user,
            specialization="Neurology",
            qualification="MBBS",
            experience_years=3,
            consultation_fee=Decimal("1200.00"),
            phone="03009998877",
        )

        report = self.create_lab_report(doctor=another_doctor)

        self.client.force_authenticate(user=self.doctor_user)

        response = self.client.patch(
            reverse(
                "lab-report-update-api",
                kwargs={"pk": report.pk},
            ),
            {"result": "Unauthorized"},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
