from pathlib import Path

from django.core.exceptions import ValidationError


MAX_FILE_SIZE = 5 * 1024 * 1024

ALLOWED_FILE_SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}


def validate_lab_report_file(uploaded_file):
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValidationError(
            "File size must not exceed 5 MB."
        )

    extension = Path(uploaded_file.name).suffix.lower()

    if extension not in ALLOWED_FILE_SIGNATURES:
        raise ValidationError(
            "Only PDF, JPG, JPEG and PNG files are allowed."
        )

    uploaded_file.seek(0)
    file_header = uploaded_file.read(16)
    uploaded_file.seek(0)

    valid_signatures = ALLOWED_FILE_SIGNATURES[extension]

    if not any(
        file_header.startswith(signature)
        for signature in valid_signatures
    ):
        raise ValidationError(
            "The uploaded file does not match its file extension."
        )
