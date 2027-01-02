from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


User = get_user_model()


class CustomUserManagerTests(TestCase):

    def test_create_superuser_defaults_to_admin_role(self):
        user = User.objects.create_superuser(
            username="superuser_role_test",
            email="admin@example.com",
            password="TestPassword123!",
        )

        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_active)

    def test_create_superuser_preserves_explicit_role(self):
        user = User.objects.create_superuser(
            username="explicit_role_test",
            email="doctor_admin@example.com",
            password="TestPassword123!",
            role=User.Role.DOCTOR,
        )

        self.assertEqual(user.role, User.Role.DOCTOR)
        self.assertTrue(user.is_superuser)


class DashboardTests(TestCase):

    def setUp(self):
        self.roles = [
            "ADMIN",
            "DOCTOR",
            "PATIENT",
            "RECEPTIONIST",
        ]

    def create_user(self, role):
        return User.objects.create_user(
            username=f"{role.lower()}_dashboard_test",
            password="TestPassword123!",
            role=role,
        )

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response.url)

    def test_all_roles_can_access_their_dashboard(self):
        for role in self.roles:
            with self.subTest(role=role):
                user = self.create_user(role)
                self.client.force_login(user)

                response = self.client.get(reverse("dashboard"))

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.context["role"], role)
                self.assertTemplateUsed(
                    response,
                    "accounts/dashboard.html",
                )

                self.client.logout()

    def test_admin_sees_hospital_statistics(self):
        user = self.create_user("ADMIN")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        labels = [
            stat["label"]
            for stat in response.context["stats"]
        ]

        self.assertIn("Total Patients", labels)
        self.assertIn("Total Doctors", labels)
        self.assertIn("Appointments", labels)
        self.assertIn("Invoices", labels)

    def test_doctor_sees_doctor_specific_statistics(self):
        user = self.create_user("DOCTOR")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        labels = [
            stat["label"]
            for stat in response.context["stats"]
        ]

        self.assertIn("My Appointments", labels)
        self.assertIn("My Prescriptions", labels)
        self.assertIn("My Lab Reports", labels)
        self.assertNotIn("Total Patients", labels)

    def test_patient_sees_patient_specific_statistics(self):
        user = self.create_user("PATIENT")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        labels = [
            stat["label"]
            for stat in response.context["stats"]
        ]

        self.assertIn("My Appointments", labels)
        self.assertIn("My Prescriptions", labels)
        self.assertIn("My Invoices", labels)
        self.assertNotIn("Total Doctors", labels)

    def test_receptionist_sees_hospital_statistics(self):
        user = self.create_user("RECEPTIONIST")
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        labels = [
            stat["label"]
            for stat in response.context["stats"]
        ]

        self.assertIn("Total Patients", labels)
        self.assertIn("Appointments", labels)
        self.assertIn("Invoices", labels)

        self.assertNotContains(
            response,
            reverse("doctor-register"),
        )