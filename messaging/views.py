from dal import autocomplete
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin

from shared.utils import running_in_test_env
from sync.connections import zulip_api_messages, zulip_api_voting

from .models import Message, VotingMessage


class MessageSendView(SingleObjectMixin, TemplateView):
    template_name = "admin/message_send.html"
    model = Message
    self_page_redirect = "admin:messaging_message_send"
    change_page_redirect = "admin:messaging_message_change"
    zulip_api = zulip_api_messages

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
            email = message.make_email_message(
                request.user.person, subject_postfix="(test)"
            )
            try:
                email.send()
                messages.success(request, "Testovací email byl odeslán.")
            except:
                messages.error(
                    request, "Došlo k chybě při odesílání testovacího emailu."
                )
            return redirect(self.self_page_redirect, pk=message.id)

        if "_send_test_zulip" in request.POST:
            success = self.zulip_api.send_message_to_user(
                request.user.person.zulip_id, message.body_with_subject_and_user
            )
            if success:
                messages.success(request, "Testovací zpráva na Zulip byla odeslána.")
            else:
                messages.error(
                    request, "Došlo k chybě při odesílání testovací zprávy na Zulip."
                )
            return redirect(self.self_page_redirect, pk=message.id)

        if "_send" in request.POST:
            message.schedule_send_or_send_now()
            if message.is_scheduled:
                messages.success(request, "Odeslání zprávy bylo naplánováno.")
            else:
                messages.success(request, "Zpráva byla odeslána.")

        return redirect(self.change_page_redirect, object_id=message.id)


class VotingMessageSendView(MessageSendView):
    template_name = "admin/voting_message_send.html"
    model = VotingMessage
    self_page_redirect = "admin:messaging_votingmessage_send"
    change_page_redirect = "admin:messaging_votingmessage_change"
    zulip_api = zulip_api_voting


class MessageUserAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = get_user_model().objects.exclude(message=None)
        if self.q:
            qs = qs.filter(
                Q(first_name__unaccent__icontains=self.q)
                | Q(last_name__unaccent__icontains=self.q)
            )
        return qs
