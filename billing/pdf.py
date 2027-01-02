from io import BytesIO

from django.http import FileResponse
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


def generate_invoice_pdf(invoice):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        textColor=colors.HexColor("#174A6E"),
        fontSize=22,
        spaceAfter=20,
    )

    story = [
        Paragraph("HOSPITAL MANAGEMENT SYSTEM", title_style),
        Paragraph("PATIENT INVOICE", styles["Heading2"]),
        Spacer(1, 12),
    ]

    patient_name = (
        invoice.patient.user.get_full_name()
        or invoice.patient.user.username
    )

    doctor_name = (
        invoice.doctor.user.get_full_name()
        or invoice.doctor.user.username
    )

    invoice_date = timezone.localtime(
        invoice.issued_at
    ).strftime("%d %B %Y")

    data = [
        ["Invoice Number", invoice.invoice_number],
        ["Invoice Date", invoice_date],
        ["Patient", patient_name],
        ["Doctor", doctor_name],
        ["Specialization", invoice.doctor.specialization],
        [
            "Appointment Date",
            invoice.appointment.appointment_date.strftime("%d %B %Y"),
        ],
        [
            "Appointment Time",
            (
                f"{invoice.appointment.start_time.strftime('%H:%M')} - "
                f"{invoice.appointment.end_time.strftime('%H:%M')}"
            ),
        ],
        ["Payment Status", invoice.get_status_display()],
        ["Consultation Fee", f"Rs. {invoice.amount:,.2f}"],
    ]

    table = Table(data, colWidths=[55 * mm, 105 * mm])

    table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EAF1F5")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#222222")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 9),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ])
    )

    story.extend([
        table,
        Spacer(1, 25),
        Paragraph(
            "Thank you for choosing our hospital.",
            styles["Normal"],
        ),
    ])

    document.build(story)

    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f"{invoice.invoice_number}.pdf",
        content_type="application/pdf",
    )