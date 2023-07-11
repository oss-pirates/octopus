from dal_admin_filters import AutocompleteFilter

from octopus.utils import RadioListFilter


class IsSentListFilter(RadioListFilter):
    title = "odeslána"
    parameter_name = "is_sent"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(sent_at=None)
        if self.value() == "no":
            return queryset.filter(sent_at=None)
        return queryset


class MessageUserFilter(AutocompleteFilter):
    title = "uživatel"
    field_name = "user"
    autocomplete_url = "admin:message_user_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}
