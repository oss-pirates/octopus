from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.views import View

from .models import EmailAccount


class ResetEmailAccountPasswordView(View):
    def get(self, request, id, *args, **kwargs):
        account = EmailAccount.objects.get(id=id)
        password = account.reset_smtp_password()
        messages.success(request, f"heslo bylo změněno na: {password}")
        return redirect(reverse("admin:emails_emailaccount_change", args=(id,)))
