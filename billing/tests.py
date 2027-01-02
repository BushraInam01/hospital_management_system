from datetime import date, time
from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from rest_framework.test import APITestCase

from accounts.models import CustomUser
from appointments.models import Appointment
from billing.models import Invoice
from billing.services import create_invoice, update_invoice_status
from doctors.models import Doctor
from patients.models import Patient


class BillingTestDataMixin:

    def create_user(self, username, role):
        return CustomUser.objects.create_user(
            username=username,
            password="TestPassword123!",
            role=role,
        )

    def create_test_data(self):
        self.admin = self.create_user(
            "billing_admin",
            CustomUser.Role.ADMIN,
        )
        self.receptionist = self.create_user(
            "billing_receptionist",
            CustomUser.Role.RECEPTIONIST,
        )
        self.doctor_user = self.create_user(
            "billing_doctor",
            CustomUser.Role.DOCTOR,
        )
        self.patient_user = self.create_user(
            "billing_patient",
            CustomUser.Role.PATIENT,
        )

        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Cardiology",
            qualification="MBBS",
            experience_years=5,
            consultation_fee=Decimal("2500.00"),
            phone="03001234567",
        )

        self.patient = Patient.objects.create(
            user=self.patient_user,
            father_name="Test Father",
            date_of_birth=date(2000, 1, 1),
            gender=Patient.Gender.MALE,
            blood_group=Patient.BloodGroup.A_POSITIVE,
            phone="03001234567",
            address="Test Address",
        )

        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=date(2027, 1, 4),
            start_time=time(10, 0),
            end_time=time(10, 30),
            status=Appointment.Status.PENDING,
            reason="General checkup",
        )


class InvoiceServiceTests(BillingTestDataMixin, TestCase):

    def setUp(self):
        self.create_test_data()

    def test_admin_can_create_invoice(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        self.assertEqual(invoice.patient, self.patient)
        self.assertEqual(invoice.doctor, self.doctor)
        self.assertEqual(invoice.amount, Decimal("2500.00"))
        self.assertEqual(invoice.status, Invoice.Status.UNPAID)

    def test_receptionist_can_create_invoice(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.receptionist,
        )

        self.assertIsNotNone(invoice.pk)

    def test_completed_appointment_invoice_can_be_created(self):
        self.appointment.status = Appointment.Status.COMPLETED
        self.appointment.save()

        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        self.assertIsNotNone(invoice.pk)
        self.assertEqual(invoice.appointment, self.appointment)

    def test_doctor_cannot_create_invoice(self):
        with self.assertRaises(PermissionDenied):
            create_invoice(
                appointment=self.appointment,
                created_by=self.doctor_user,
            )

    def test_patient_cannot_create_invoice(self):
        with self.assertRaises(PermissionDenied):
            create_invoice(
                appointment=self.appointment,
                created_by=self.patient_user,
            )

    def test_unauthenticated_user_cannot_create_invoice(self):
        from django.contrib.auth.models import AnonymousUser

        with self.assertRaises(PermissionDenied):
            create_invoice(
                appointment=self.appointment,
                created_by=AnonymousUser(),
            )

    def test_duplicate_invoice_is_rejected(self):
        create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        with self.assertRaises(ValidationError):
            create_invoice(
                appointment=self.appointment,
                created_by=self.admin,
            )

    def test_cancelled_appointment_invoice_is_rejected(self):
        self.appointment.status = Appointment.Status.CANCELLED
        self.appointment.save()

        with self.assertRaises(ValidationError):
            create_invoice(
                appointment=self.appointment,
                created_by=self.admin,
            )

    def test_admin_can_update_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        updated_invoice = update_invoice_status(
            invoice=invoice,
            status=Invoice.Status.PAID,
            updated_by=self.admin,
        )

        self.assertEqual(updated_invoice.status, Invoice.Status.PAID)

    def test_receptionist_can_update_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        updated_invoice = update_invoice_status(
            invoice=invoice,
            status=Invoice.Status.PAID,
            updated_by=self.receptionist,
        )

        self.assertEqual(updated_invoice.status, Invoice.Status.PAID)

    def test_patient_cannot_update_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        with self.assertRaises(PermissionDenied):
            update_invoice_status(
                invoice=invoice,
                status=Invoice.Status.PAID,
                updated_by=self.patient_user,
            )

    def test_invalid_invoice_status_is_rejected(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        with self.assertRaises(ValidationError):
            update_invoice_status(
                invoice=invoice,
                status="INVALID",
                updated_by=self.admin,
            )

    def test_cancelled_invoice_cannot_be_updated(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        invoice.status = Invoice.Status.CANCELLED
        invoice.save()

        with self.assertRaises(ValidationError):
            update_invoice_status(
                invoice=invoice,
                status=Invoice.Status.PAID,
                updated_by=self.admin,
            )


class InvoiceFrontendTests(BillingTestDataMixin, TestCase):

    def setUp(self):
        self.create_test_data()

    def test_admin_can_view_invoice_list(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("invoice-list"))

        self.assertEqual(response.status_code, 200)

    def test_patient_can_view_own_invoice_list(self):
        create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_login(self.patient_user)

        response = self.client.get(reverse("invoice-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["invoices"]), 1)

    def test_patient_cannot_see_other_patient_invoice(self):
        other_user = self.create_user(
            "another_billing_patient",
            CustomUser.Role.PATIENT,
        )

        other_patient = Patient.objects.create(
            user=other_user,
            father_name="Other Father",
            date_of_birth=date(1999, 1, 1),
            gender=Patient.Gender.MALE,
            phone="03001112222",
            address="Other Address",
        )

        appointment = Appointment.objects.create(
            patient=other_patient,
            doctor=self.doctor,
            appointment_date=date(2027, 1, 5),
            start_time=time(11, 0),
            end_time=time(11, 30),
            status=Appointment.Status.PENDING,
            reason="Other checkup",
        )

        create_invoice(
            appointment=appointment,
            created_by=self.admin,
        )

        self.client.force_login(self.patient_user)

        response = self.client.get(reverse("invoice-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["invoices"]), 0)

    def test_patient_cannot_open_invoice_creation_page(self):
        self.client.force_login(self.patient_user)

        response = self.client.get(reverse("invoice-create"))

        self.assertEqual(response.status_code, 403)

    def test_admin_can_open_invoice_creation_page(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("invoice-create"))

        self.assertEqual(response.status_code, 200)

    def test_admin_can_generate_invoice_from_frontend(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("invoice-create"),
            {"appointment": self.appointment.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Invoice.objects.filter(
                appointment=self.appointment
            ).exists()
        )

    def test_admin_can_generate_invoice_for_completed_appointment_from_frontend(self):
        self.appointment.status = Appointment.Status.COMPLETED
        self.appointment.save()

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("invoice-create"),
            {"appointment": self.appointment.pk},
        )

        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            Invoice.objects.filter(
                appointment=self.appointment
            ).exists()
        )

    def test_patient_cannot_update_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse("invoice-status-update", args=[invoice.pk])
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_update_invoice_status_from_frontend(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("invoice-status-update", args=[invoice.pk]),
            {"status": Invoice.Status.PAID},
        )

        self.assertEqual(response.status_code, 302)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, Invoice.Status.PAID)

    def test_cancelled_invoice_cannot_be_updated_from_frontend(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        invoice.status = Invoice.Status.CANCELLED
        invoice.save()

        self.client.force_login(self.admin)

        response = self.client.post(
            reverse("invoice-status-update", args=[invoice.pk]),
            {"status": Invoice.Status.PAID},
        )

        self.assertEqual(response.status_code, 200)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, Invoice.Status.CANCELLED)

    def test_logged_out_user_is_redirected_from_invoice_creation(self):
        response = self.client.get(reverse("invoice-create"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_logged_out_user_is_redirected_from_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        response = self.client.get(
            reverse("invoice-status-update", args=[invoice.pk])
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_patient_can_download_own_invoice_pdf(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_login(self.patient_user)

        response = self.client.get(
            reverse("invoice-download", args=[invoice.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        pdf_content = b"".join(response.streaming_content)
        self.assertTrue(pdf_content.startswith(b"%PDF"))

    def test_patient_cannot_download_another_patient_invoice(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        other_user = self.create_user(
            "other_pdf_patient",
            CustomUser.Role.PATIENT,
        )
        self.client.force_login(other_user)

        response = self.client.get(
            reverse("invoice-download", args=[invoice.pk])
        )

        self.assertEqual(response.status_code, 404)


class InvoiceAPITests(BillingTestDataMixin, APITestCase):

    def setUp(self):
        self.create_test_data()

    def test_authenticated_user_can_list_invoices(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("invoice-api"))

        self.assertEqual(response.status_code, 200)

    def test_patient_can_only_see_own_invoices(self):
        create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.get(reverse("invoice-api"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_admin_can_create_invoice_through_api(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("invoice-api"),
            {"appointment": self.appointment.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Invoice.objects.filter(
                appointment=self.appointment
            ).exists()
        )

    def test_admin_can_create_invoice_for_completed_appointment_through_api(self):
        self.appointment.status = Appointment.Status.COMPLETED
        self.appointment.save()

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            reverse("invoice-api"),
            {"appointment": self.appointment.pk},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Invoice.objects.filter(
                appointment=self.appointment
            ).exists()
        )

    def test_patient_cannot_update_invoice_status_through_api(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_authenticate(user=self.patient_user)

        response = self.client.patch(
            reverse("invoice-status-api", args=[invoice.pk]),
            {"status": Invoice.Status.PAID},
            format="json",
        )

        self.assertIn(response.status_code, (403, 404))

    def test_admin_can_update_invoice_status_through_api(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("invoice-status-api", args=[invoice.pk]),
            {"status": Invoice.Status.PAID},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, Invoice.Status.PAID)

    def test_empty_patch_does_not_update_invoice_status(self):
        invoice = create_invoice(
            appointment=self.appointment,
            created_by=self.admin,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse("invoice-status-api", args=[invoice.pk]),
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        invoice.refresh_from_db()
        self.assertEqual(invoice.status, Invoice.Status.UNPAID)