from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import FormView, ListView, UpdateView

from rest_framework import generics
from rest_framework.permissions import BasePermission, IsAuthenticated

from accounts.models import CustomUser
from billing.forms import InvoiceCreateForm, InvoiceStatusForm
from billing.models import Invoice
from billing.pdf import generate_invoice_pdf
from billing.serializers import InvoiceSerializer, InvoiceStatusSerializer
from billing.services import create_invoice, update_invoice_status


def get_invoice_queryset(user):
    queryset = Invoice.objects.select_related(
        "patient__user",
        "doctor__user",
        "appointment",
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


class CanCreateInvoice(BasePermission):

    def has_permission(self, request, view):
        if request.method == "POST":
            return request.user.role in (
                CustomUser.Role.ADMIN,
                CustomUser.Role.RECEPTIONIST,
            )

        return True


class InvoiceListView(LoginRequiredMixin, ListView):
    model = Invoice
    template_name = "billing/invoice_list.html"
    context_object_name = "invoices"

    def get_queryset(self):
        return get_invoice_queryset(self.request.user)


class InvoiceCreateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    FormView,
):
    template_name = "billing/invoice_form.html"
    form_class = InvoiceCreateForm
    success_url = reverse_lazy("invoice-list")

    def test_func(self):
        return self.request.user.role in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
        )

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        try:
            create_invoice(
                appointment=form.cleaned_data["appointment"],
                created_by=self.request.user,
            )
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)

        return super().form_valid(form)


class InvoiceStatusUpdateView(
    LoginRequiredMixin,
    UserPassesTestMixin,
    UpdateView,
):
    model = Invoice
    form_class = InvoiceStatusForm
    template_name = "billing/invoice_status_form.html"
    success_url = reverse_lazy("invoice-list")

    def test_func(self):
        return self.request.user.role in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
        )

    def get_queryset(self):
        return get_invoice_queryset(self.request.user)

    def form_valid(self, form):
        invoice = get_object_or_404(
            self.get_queryset(),
            pk=self.object.pk,
        )

        try:
            update_invoice_status(
                invoice=invoice,
                status=form.cleaned_data["status"],
                updated_by=self.request.user,
            )
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)

        return redirect(self.get_success_url())


class InvoicePDFView(LoginRequiredMixin, View):
    http_method_names = ["get", "head", "options"]

    def get(self, request, *args, **kwargs):
        invoice = get_object_or_404(
            get_invoice_queryset(request.user),
            pk=kwargs["pk"],
        )
        return generate_invoice_pdf(invoice)


class InvoiceListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated, CanCreateInvoice]

    def get_queryset(self):
        return get_invoice_queryset(self.request.user)


class InvoiceStatusAPIView(generics.UpdateAPIView):
    serializer_class = InvoiceStatusSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["patch", "put", "head", "options"]

    def get_queryset(self):
        user = self.request.user

        if user.role not in (
            CustomUser.Role.ADMIN,
            CustomUser.Role.RECEPTIONIST,
        ):
            return Invoice.objects.none()

        return Invoice.objects.all()