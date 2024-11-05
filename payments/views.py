from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import FormView

from .forms import (
    PaymentIgnoreForm,
    PaymentPairingForm,
    PaymentReturnForm,
    PaymentUnpairingForm,
)
from .models import Payment


class PaymentPairingView(PermissionRequiredMixin, FormView):
    template_name = "admin/payment_pairing.html"
    form_class = PaymentPairingForm
    permission_required = "payments.can_pair_payments"

    def get_success_url(self):
        return reverse("admin:payments_payment_change", args=(self.kwargs["id"],))

    def get_payment(self):
        return Payment.objects.get(id=self.kwargs["id"])

    def get(self, request, *args, **kwargs):
        payment = self.get_payment()

        if payment.status != Payment.Status.NEW:
            messages.warning(self.request, "Párovat lze pouze nové nespárované platby.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["payment"] = self.get_payment()
        context["title"] = "platba: párování"
        return context

    def form_valid(self, form):
        payment = self.get_payment()
        person = form.cleaned_data["person"]
        payment._change_reason = "ruční spárování platby"
        payment.pair_with_person(person, user=self.request.user)
        return super().form_valid(form)


class PaymentReturnView(PermissionRequiredMixin, FormView):
    template_name = "admin/payment_return.html"
    form_class = PaymentReturnForm
    permission_required = "payments.can_pair_payments"

    def get_success_url(self):
        return reverse("admin:payments_payment_change", args=(self.kwargs["id"],))

    def get_payment(self):
        return Payment.objects.get(id=self.kwargs["id"])

    def get(self, request, *args, **kwargs):
        payment = self.get_payment()

        if payment.status not in [
            Payment.Status.NEW,
            Payment.Status.REPEATED,
            Payment.Status.INSUFFICIENT,
        ]:
            messages.warning(
                self.request, "Vracet lze pouze nové, opakované a nedostatečné platby."
            )
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "platba: vrácení"
        context["payment"] = self.get_payment()
        return context

    def form_valid(self, form):
        payment = self.get_payment()
        payment.status = Payment.Status.RETURNED
        payment._change_reason = "ruční vrácení platby"
        payment.save()
        messages.success(self.request, "Platba byla nastavena jako vrácená.")
        return super().form_valid(form)


class PaymentIgnoreView(PermissionRequiredMixin, FormView):
    template_name = "admin/payment_ignore.html"
    form_class = PaymentIgnoreForm
    permission_required = "payments.can_pair_payments"

    def get_success_url(self):
        return reverse("admin:payments_payment_change", args=(self.kwargs["id"],))

    def get_payment(self):
        return Payment.objects.get(id=self.kwargs["id"])

    def get(self, request, *args, **kwargs):
        payment = self.get_payment()

        if payment.status not in [
            Payment.Status.NEW,
            Payment.Status.REPEATED,
            Payment.Status.INSUFFICIENT,
        ]:
            messages.warning(
                self.request, "Odložit lze pouze nové, opakované a nedostatečné platby."
            )
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "platba: odložení"
        context["payment"] = self.get_payment()
        return context

    def form_valid(self, form):
        payment = self.get_payment()
        payment.status = Payment.Status.IGNORED
        payment._change_reason = "ruční odložení platby"
        payment.save()
        messages.success(self.request, "Platba byla nastavena jako odložená.")
        return super().form_valid(form)


class PaymentUnpairingView(PermissionRequiredMixin, FormView):
    template_name = "admin/payment_unpairing.html"
    form_class = PaymentUnpairingForm
    permission_required = "payments.can_pair_payments"

    def get_success_url(self):
        return reverse("admin:payments_payment_change", args=(self.kwargs["id"],))

    def get_payment(self):
        return Payment.objects.get(id=self.kwargs["id"])

    def get(self, request, *args, **kwargs):
        payment = self.get_payment()

        if payment.status not in [
            Payment.Status.REPEATED,
        ]:
            messages.warning(self.request, "Odpárovat lze pouze opakované platby.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "platba: odpárování"
        context["payment"] = self.get_payment()
        return context

    def form_valid(self, form):
        payment = self.get_payment()
        payment.status = Payment.Status.NEW
        payment.person = None
        payment.is_paired_automatically = False
        payment._change_reason = "ruční odpárování platby"
        payment.save()
        messages.success(self.request, "Platba byla odpárována.")
        return super().form_valid(form)
