from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View


from rest_framework import generics, serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied

from accounts.models import CustomUser

from .forms import (
    LabReportRequestForm,
    LabReportUpdateForm,
    PrescriptionForm,
    PrescriptionItemFormSet,
)
from .models import LabReport, Prescription
from .serializers import (
    LabReportSerializer,
    LabReportUpdateSerializer,
    PrescriptionSerializer,
)
from .services import (
    create_lab_report,
    create_prescription,
    update_lab_report,
)


def get_prescription_queryset(user):
    queryset = Prescription.objects.select_related(
        "patient",
        "patient__user",
        "doctor",
        "doctor__user",
    ).prefetch_related("items")

    if user.role == CustomUser.Role.PATIENT:
        return queryset.filter(patient__user=user)

    if user.role == CustomUser.Role.DOCTOR:
        return queryset.filter(doctor__user=user)

    if user.role in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.RECEPTIONIST,
    ):
        return queryset

    return queryset.none()


def get_lab_report_queryset(user):
    queryset = LabReport.objects.select_related(
        "patient",
        "patient__user",
        "doctor",
        "doctor__user",
    )

    if user.role == CustomUser.Role.PATIENT:
        return queryset.filter(patient__user=user)

    if user.role == CustomUser.Role.DOCTOR:
        return queryset.filter(doctor__user=user)

    if user.role in (
        CustomUser.Role.ADMIN,
        CustomUser.Role.RECEPTIONIST,
    ):
        return queryset

    return queryset.none()


class PrescriptionListView(LoginRequiredMixin, View):

    def get(self, request):
        prescriptions = get_prescription_queryset(request.user)

        return render(
            request,
            "prescriptions/prescription_list.html",
            {"prescriptions": prescriptions},
        )


class PrescriptionCreateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    def test_func(self):
        return self.request.user.role == CustomUser.Role.DOCTOR

    def get(self, request):
        form = PrescriptionForm()
        formset = PrescriptionItemFormSet()

        return render(
            request,
            "prescriptions/prescription_form.html",
            {
                "form": form,
                "formset": formset,
            },
        )

    def post(self, request):
        form = PrescriptionForm(request.POST)
        formset = PrescriptionItemFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            items = [
                {
                    key: value
                    for key, value in item.items()
                    if key != "id"
                }
                for item in formset.cleaned_data
                if item and not item.get("DELETE", False)
            ]

            try:
                create_prescription(
                    patient=form.cleaned_data["patient"],
                    items=items,
                    notes=form.cleaned_data["notes"],
                    created_by=request.user,
                )
            except (ValidationError, PermissionDenied) as error:
                form.add_error(None, error)
            else:
                messages.success(
                    request,
                    "Prescription created successfully.",
                )
                return redirect("prescription-list")

        return render(
            request,
            "prescriptions/prescription_form.html",
            {
                "form": form,
                "formset": formset,
            },
        )


class LabReportListView(LoginRequiredMixin, View):

    def get(self, request):
        reports = get_lab_report_queryset(request.user)

        return render(
            request,
            "prescriptions/lab_report_list.html",
            {"reports": reports},
        )


class LabReportRequestView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    def test_func(self):
        return self.request.user.role == CustomUser.Role.DOCTOR

    def get(self, request):
        form = LabReportRequestForm()

        return render(
            request,
            "prescriptions/lab_report_request.html",
            {"form": form},
        )

    def post(self, request):
        form = LabReportRequestForm(request.POST)

        if form.is_valid():
            try:
                create_lab_report(
                    patient=form.cleaned_data["patient"],
                    test_name=form.cleaned_data["test_name"],
                    description=form.cleaned_data["description"],
                    created_by=request.user,
                )
            except (ValidationError, PermissionDenied) as error:
                form.add_error(None, error)
            else:
                messages.success(
                    request,
                    "Lab test request created successfully.",
                )
                return redirect("lab-report-list")

        return render(
            request,
            "prescriptions/lab_report_request.html",
            {"form": form},
        )


class LabReportUpdateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    View,
):
    def test_func(self):
        return self.request.user.role in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.DOCTOR,
        )

    def get_report(self):
        return get_object_or_404(
            get_lab_report_queryset(self.request.user),
            pk=self.kwargs["pk"],
        )

    def get(self, request, pk):
        report = self.get_report()
        form = LabReportUpdateForm(instance=report)

        return render(
            request,
            "prescriptions/lab_report_update.html",
            {
                "form": form,
                "report": report,
            },
        )

    def post(self, request, pk):
        report = self.get_report()
        form = LabReportUpdateForm(
            request.POST,
            request.FILES,
            instance=report,
        )

        if form.is_valid():
            try:
                update_lab_report(
                    lab_report=report,
                    result=form.cleaned_data["result"],
                    report_file=form.cleaned_data["report_file"],
                    status=form.cleaned_data["status"],
                    updated_by=request.user,
                )
            except (ValidationError, PermissionDenied) as error:
                form.add_error(None, error)
            else:
                messages.success(
                    request,
                    "Lab report updated successfully.",
                )
                return redirect("lab-report-list")

        return render(
            request,
            "prescriptions/lab_report_update.html",
            {
                "form": form,
                "report": report,
            },
        )


class LabReportDownloadView(LoginRequiredMixin, View):

    def get(self, request, pk):
        report = get_object_or_404(
            get_lab_report_queryset(request.user),
            pk=pk,
        )

        if not report.report_file:
            raise PermissionDenied("No report file is available.")

        return FileResponse(
            report.report_file.open("rb"),
            as_attachment=True,
            filename=report.report_file.name.split("/")[-1],
        )


class PrescriptionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = PrescriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_prescription_queryset(self.request.user)

    def create(self, request, *args, **kwargs):
        if request.user.role != CustomUser.Role.DOCTOR:
            raise PermissionDenied(
                "Only Doctors can create prescriptions."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            prescription = create_prescription(
                patient=validated_data["patient"],
                items=validated_data["items"],
                notes=validated_data.get("notes", ""),
                created_by=request.user,
            )
        except ValidationError as error:
            raise serializers.ValidationError(error.messages) from error

        output_serializer = self.get_serializer(prescription)

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class LabReportListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LabReportSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_lab_report_queryset(self.request.user)

    def create(self, request, *args, **kwargs):
        if request.user.role != CustomUser.Role.DOCTOR:
            raise PermissionDenied(
                "Only Doctors can create lab test requests."
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        validated_data = serializer.validated_data

        try:
            report = create_lab_report(
                patient=validated_data["patient"],
                test_name=validated_data["test_name"],
                description=validated_data.get("description", ""),
                created_by=request.user,
            )
        except ValidationError as error:
            raise serializers.ValidationError(error.messages) from error

        output_serializer = self.get_serializer(report)

        return Response(
            output_serializer.data,
            status=status.HTTP_201_CREATED,
        )


class LabReportUpdateAPIView(generics.UpdateAPIView):
    serializer_class = LabReportUpdateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return get_lab_report_queryset(self.request.user)

    def get_object(self):
        if self.request.user.role not in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.DOCTOR,
        ):
            raise DRFPermissionDenied(
                "Only Admin or Doctor can update lab reports."
            )

        return super().get_object()

    def perform_update(self, serializer):
        report = serializer.instance
        data = serializer.validated_data

        try:
            updated_report = update_lab_report(
                lab_report=report,
                result=data.get("result", report.result),
                report_file=data.get("report_file"),
                status=data.get("status", report.status),
                updated_by=self.request.user,
            )
        except ValidationError as error:
            raise serializers.ValidationError(
                error.messages
            ) from error

        serializer.instance = updated_report
