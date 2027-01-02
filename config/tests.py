from django.core.exceptions import ValidationError as DjangoValidationError
from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError as DRFValidationError

from config.exceptions import custom_exception_handler


class CustomExceptionHandlerTests(SimpleTestCase):

    def test_django_validation_error_is_converted_to_drf_validation_error(self):
        error = DjangoValidationError("Invalid appointment data.")

        response = custom_exception_handler(
            error,
            {"view": None},
        )

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data,
            ["Invalid appointment data."],
        )

    def test_django_field_validation_error_preserves_field_errors(self):
        error = DjangoValidationError({
            "appointment_date": ["Appointment date is invalid."],
        })

        response = custom_exception_handler(
            error,
            {"view": None},
        )

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        self.assertIn("appointment_date", response.data)

    def test_existing_drf_validation_error_is_handled(self):
        error = DRFValidationError({
            "status": ["Invalid status."],
        })

        response = custom_exception_handler(
            error,
            {"view": None},
        )

        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, 400)
        self.assertIn("status", response.data)