from dal_admin_filters import AutocompleteFilter
from django.contrib import admin


class TerminatedFilter(admin.SimpleListFilter):
    title = "zrušený"
    parameter_name = "terminated"

    def lookups(self, request, model_admin):
        return (
            ("1", "Ano"),
            ("0", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "1":
            return queryset.filter(is_terminated=True)
        if self.value() == "0":
            return queryset.filter(is_terminated=False)
        return queryset


class ActiveMembershipFilter(admin.SimpleListFilter):
    title = "aktivní členství"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return (
            ("1", "Ano"),
            ("0", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "1":
            return queryset.active()
        if self.value() == "0":
            return queryset.not_active()
        return queryset


class TeamAutocompleteFilter(AutocompleteFilter):
    title = "tým"
    field_name = "team"
    autocomplete_url = "admin:team_with_parent_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}
