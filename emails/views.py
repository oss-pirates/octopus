from dal import autocomplete
from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.views import View

from .models import EmailAccount


class ResetEmailAccountPasswordView(View):
    def get(self, request, id, *args, **kwargs):
        account = EmailAccount.objects.get(id=id)
        password = account.reset_password()
        messages.success(
            request, mark_safe(f"heslo bylo změněno na: <b><tt>{password}</tt></b>")
        )
        return redirect(reverse("admin:emails_emailaccount_change", args=(id,)))


class EmailAccountAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = EmailAccount.objects.exclude(type=EmailAccount.Type.SENDER)
        if self.q:
            qs = qs.filter(email__icontains=self.q)
        return qs
