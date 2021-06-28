from django.contrib import messages
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import FormView

from .forms import PaymentPairingForm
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

        if payment.status != Payment.NEW:
            messages.warning(self.request, "Párovat lze pouze nové nespárované platby.")
            return redirect(self.get_success_url())

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["payment"] = self.get_payment()
        return context

    def form_valid(self, form):
        payment = self.get_payment()
        person = form.cleaned_data["person"]
        payment.pair_with_person(person, user=self.request.user)
        return super().form_valid(form)
