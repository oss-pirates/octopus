from dal_admin_filters import AutocompleteFilter
from django.db.models import Q

from octopus.utils import RadioListFilter


class MessageIsSentListFilter(RadioListFilter):
    title = "odeslána"
    parameter_name = "is_sent"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
            ("scheduled", "Plán"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(sent_at=None)
        if self.value() == "no":
            return queryset.filter(sent_at=None, is_scheduled=False)
        if self.value() == "scheduled":
            return queryset.filter(is_scheduled=True, sent_at=None)
        return queryset


class VotingMessageIsSentListFilter(RadioListFilter):
    title = "odeslána"
    parameter_name = "is_sent"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
            ("scheduled", "Plán"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(
                sent_at=None, by_email=False, by_zulip=False
            ).exclude(sms_sent_at=None)
        if self.value() == "no":
            return queryset.filter(
                sent_at=None,
                is_scheduled=False,
                sms_sent_at=None,
                is_sms_scheduled=False,
            )
        if self.value() == "scheduled":
            return queryset.filter(
                Q(is_scheduled=True, sent_at=None)
                | Q(is_sms_scheduled=True, sms_sent_at=None)
            )
        return queryset


class MessageUserFilter(AutocompleteFilter):
    title = "uživatel"
    field_name = "user"
    autocomplete_url = "admin:message_user_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class MessageTemplateUserFilter(AutocompleteFilter):
    title = "uživatel"
    field_name = "user"
    autocomplete_url = "admin:message_template_user_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class MessagePersonRecipientFilter(AutocompleteFilter):
    title = "příjemce osoba"
    field_name = "person_recipients"
    autocomplete_url = "admin:message_person_recipient_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}

    def get_queryset_for_field(self, model, name):
        return model.person_recipients.through.person.get_queryset()
