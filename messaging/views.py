from dal import autocomplete
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.mail import EmailMessage
from django.db.models import Q
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin

from shared.utils import running_in_test_env
from sync.connections import zulip_api

from .models import Message


class MessageSendView(SingleObjectMixin, TemplateView):
    template_name = "admin/message_send.html"
    model = Message

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "zpráva: odeslání"
        context["message"] = self.object
        context["running_in_test_env"] = running_in_test_env()
        return context

    def post(self, request, *args, **kwargs):
        message = self.get_object()

        if "_send_test_email" in request.POST:
            email = EmailMessage(
                subject=f"{message.subject} (test)",
                body=message.body_html(),
                from_email=settings.MESSAGES_FROM_EMAIL,
                to=[request.user.person.first_available_email],
            )
            email.content_subtype = "html"
            try:
                email.send()
                messages.success(request, "Testovací email byl odeslán.")
            except:
                messages.error(
                    request, "Došlo k chybě při odesílání testovacího emailu."
                )
            return redirect("admin:messaging_message_send", pk=message.id)

        if "_send_test_zulip" in request.POST:
            success = zulip_api.send_message_to_user(
                request.user.person.zulip_id, message.body_with_subject_and_user
            )
            if success:
                messages.success(request, "Testovací zpráva na Zulip byla odeslána.")
            else:
                messages.error(
                    request, "Došlo k chybě při odesílání testovací zprávy na Zulip."
                )
            return redirect("admin:messaging_message_send", pk=message.id)

        if "_send" in request.POST:
            message.send()
            messages.success(request, "Zpráva byla odeslána.")

        return redirect("admin:messaging_message_change", object_id=message.id)


class MessageUserAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = get_user_model().objects.exclude(message=None)
        if self.q:
            qs = qs.filter(
                Q(first_name__unaccent__icontains=self.q)
                | Q(last_name__unaccent__icontains=self.q)
            )
        return qs
