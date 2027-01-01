
# Hospital Management System (HMS)

A web-based Hospital Management System built with **Django** and **Django REST Framework (DRF)**. It provides hospital administration features for managing patients, doctors, appointments, prescriptions, laboratory reports, invoices, and appointment reminders.

## Features

### 1. Patient Management
- Patient registration.
- Patient profiles and personal information.
- Medical history management.
- Role-based access to patient records.

### 2. Doctor Management
- Doctor registration and profiles.
- Doctor specialization and consultation fees.
- Weekly doctor schedules and availability.

### 3. Appointment Management
- Appointment booking.
- Doctor schedule validation.
- Prevention of overlapping appointments.
- Appointment status management.
- Patient, doctor, and receptionist access control.

### 4. Prescription Management
- Prescription creation by doctors.
- Multiple medicines per prescription.
- Dosage, frequency, duration, and instructions.
- Role-based prescription access.

### 5. Laboratory Reports
- Lab report creation and result management.
- PDF and image file uploads.
- File type and size validation.
- Secure report downloads.

### 6. Billing and Invoices
- Invoice generation from appointments.
- Invoice status management.
- PDF invoice generation using ReportLab.
- Role-based invoice access.

### 7. Role-Based Dashboards
Separate dashboard information and permissions for:
- Admin
- Doctor
- Patient
- Receptionist

### 8. Appointment Reminders
- Email and SMS reminder records.
- Automatic reminder scheduling through Django signals.
- Management command for processing due reminders.

**Development note:** Email currently uses Django's console email backend. SMS delivery is simulated through logging; a real SMS gateway has not been configured.

## Technologies Used

- Python 3.14.4
- Django 6.1.4
- Django REST Framework 3.18.3
- SQLite
- ReportLab
- HTML and CSS
- Django Class-Based Views
- Django Forms and Model Forms
- Django Signals
- Python Dotenv

## Project Structure

```text
hospital_management_system/
│
├── accounts/
├── patients/
├── doctors/
├── appointments/
├── prescriptions/
├── billing/
├── notifications/
│
├── config/
├── templates/
├── media/
│
├── .env.example
├── .gitignore
├── manage.py
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/BushraInam01/hospital_management_system.git
cd hospital_management_system
```

### 2. Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install Django==6.1.4 djangorestframework==3.18.3 python-dotenv reportlab
```

### 4. Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

Generate a new Django secret key:

```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Open `.env` and replace the placeholder `DJANGO_SECRET_KEY` with the generated key.

Keep `.env` private. Never commit it to GitHub.

### 5. Apply Migrations

```bash
python3 manage.py migrate
```

### 6. Create an Administrator

```bash
python3 manage.py createsuperuser
```

### 7. Run the Development Server

```bash
python3 manage.py runserver
```

Open the application:

- Frontend: http://127.0.0.1:8000/
- Admin Panel: http://127.0.0.1:8000/admin/

## Running Tests

Run the complete test suite:

```bash
python3 manage.py test
```

Check Django configuration:

```bash
python3 manage.py check
```

Check for pending migrations:

```bash
python3 manage.py makemigrations --check --dry-run
```

## Appointment Reminder Processing

Run the reminder management command:

```bash
python3 manage.py send_appointment_reminders
```

This processes notifications whose scheduled delivery time is due. For automatic periodic processing, configure an appropriate scheduler in the deployment environment.

## Security

- Custom Django user model.
- Role-based permissions.
- Login-required views.
- Patient-specific data access restrictions.
- Secure file download views.
- CSRF protection.
- Environment-based secret key configuration.
- Uploaded file type and size validation.

## Project Purpose

This project was developed as a practical learning project to implement Django frontend development, REST APIs, role-based permissions, business logic in a services layer, document management, PDF generation, and Django signals.