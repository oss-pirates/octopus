from dal import autocomplete
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.html import format_html
from django.views.generic import TemplateView, View
from django.views.generic.detail import SingleObjectMixin

from people.models import Person
from shared.utils import running_in_test_env
from sync.connections import zulip_api_messages, zulip_api_voting

from .models import Message, MessagePersonRecipient, VotingMessage


class MessageSendView(SingleObjectMixin, TemplateView):
    template_name = "admin/message_send.html"
    model = Message
    self_page_redirect = "admin:messaging_message_send"
    change_page_redirect = "admin:messaging_message_change"
    zulip_api = zulip_api_messages

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()

        if request.user != self.object.user:
            return redirect(self.change_page_redirect, object_id=self.object.id)

        if self.object.is_sent:
            return redirect(self.change_page_redirect, object_id=self.object.id)

        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "zpráva: odeslání"
        context["message"] = self.object
        context["running_in_test_env"] = running_in_test_env()
        context["late_sms_warning"] = self.late_sms_warning()
        return context

    def post(self, request, *args, **kwargs):
        message = self.get_object()

        if message.is_sent:
            return redirect(self.change_page_redirect, object_id=self.object.id)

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

    def late_sms_warning(self):
        if self.object.by_sms_info or self.object.by_sms_for_cf:
            if self.object.schedule_send_at:
                when = self.object.schedule_send_at
            else:
                when = timezone.now()
            hour = timezone.localtime(when).hour
            if hour >= 20 or hour < 8:
                return True
        return False


class VotingMessageSendView(MessageSendView):
    template_name = "admin/voting_message_send.html"
    model = VotingMessage
    self_page_redirect = "admin:messaging_votingmessage_send"
    change_page_redirect = "admin:messaging_votingmessage_change"
    zulip_api = zulip_api_voting

    def late_sms_warning(self):
        return False


class MessageUserAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = (
            get_user_model()
            .objects.exclude(message=None)
            .order_by("last_name", "first_name")
        )
        if self.q:
            qs = qs.filter(
                Q(first_name__unaccent__icontains=self.q)
                | Q(last_name__unaccent__icontains=self.q)
            )
        return qs


class MessageTemplateUserAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = (
            get_user_model()
            .objects.exclude(messagetemplate=None)
            .order_by("last_name", "first_name")
        )
        if self.q:
            qs = qs.filter(
                Q(first_name__unaccent__icontains=self.q)
                | Q(last_name__unaccent__icontains=self.q)
            )
        return qs


class MessagePersonRecipientAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        ids = MessagePersonRecipient.objects.values_list(
            "person_id", flat=True
        ).distinct()
        qs = Person.objects.active().filter(id__in=ids)

        if self.q:
            qs = qs.search(self.q)

        return qs.select_related("home_team__region")

    def get_result_label(self, item):
        team_name = item.home_team_full_name() if item.home_team else "bez zařazení"
        return format_html(
            '{} <span class="text-quiet">&nbsp;|&nbsp; {}</span>',
            item.name_with_status_mark(),
            team_name,
        )


class AddRecipientsToMessageView(TemplateView):
    template_name = "admin/add_recipients_to_message.html"

    def get_people(self):
        ids = self.request.GET.get("person_ids", set())
        if ids:
            ids = set(map(int, ids.split(",")))
        return Person.objects.filter(id__in=ids, contact_by_koks=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["people"] = self.get_people()
        context["messages_list"] = Message.objects.filter(
            user=self.request.user, sent_at=None, is_scheduled=False
        ).order_by("-created_at")
        return context

    def post(self, request, *args, **kwargs):
        message_id = int(request.POST.get("message_id"))
        message = Message.objects.get(id=message_id)
        people = self.get_people()
        message.people.add(*people)
        messages.success(request, "Vybrané osoby byly přidány jako příjmeci zprávy.")
        return redirect("admin:messaging_message_change", object_id=message.id)


class MessageCancelSendView(SingleObjectMixin, View):
    model = Message
    change_page_redirect = "admin:messaging_message_change"

    def get(self, request, *args, **kwargs):
        message = self.get_object()

        if request.user != message.user:
            return redirect(self.change_page_redirect, object_id=message.id)

        if message.is_sent:
            messages.warning(
                request, "Zpráva již byla odeslána. Odeslání nejde zrušit."
            )
        elif not message.is_scheduled:
            messages.error(request, "Zpráva není naplánována. Odeslání nejde zrušit.")
        else:
            message.is_scheduled = False
            message.save()
            messages.success(request, "Plánované odeslání zprávy bylo zrušeno.")

        return redirect(self.change_page_redirect, object_id=message.id)


class VotingMessageCancelSendView(SingleObjectMixin, View):
    model = VotingMessage
    change_page_redirect = "admin:messaging_votingmessage_change"

    def get(self, request, *args, **kwargs):
        message = self.get_object()

        if request.user != message.user:
            return redirect(self.change_page_redirect, object_id=message.id)

        if message.is_sent or message.is_sms_sent:
            messages.warning(
                request, "Zpráva již byla odeslána. Odeslání nejde zrušit."
            )
        elif not (message.is_scheduled or message.is_sms_scheduled):
            messages.error(request, "Zpráva není naplánována. Odeslání nejde zrušit.")
        else:
            message.is_scheduled = False
            message.is_sms_scheduled = False
            message.save()
            messages.success(request, "Plánované odeslání zprávy bylo zrušeno.")

        return redirect(self.change_page_redirect, object_id=message.id)
