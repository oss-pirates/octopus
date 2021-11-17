from dal_admin_filters import AutocompleteFilter
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

from .models import Team


class TerminatedFilter(admin.SimpleListFilter):
    title = "zrušený"
    parameter_name = "terminated"

    def lookups(self, request, model_admin):
        return (
            ("all", _("All")),
            ("yes", _("Yes")),
            (None, _("No")),
        )

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset.filter(is_terminated=False)
        if self.value() == "yes":
            return queryset.filter(is_terminated=True)
        return queryset

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            if lookup is None:
                yield {
                    "selected": self.value() is None,
                    "query_string": changelist.get_query_string(
                        remove=[self.parameter_name]
                    ),
                    "display": title,
                }
            else:
                yield {
                    "selected": self.value() == str(lookup),
                    "query_string": changelist.get_query_string(
                        {self.parameter_name: lookup}
                    ),
                    "display": title,
                }


class ActiveMembershipFilter(admin.SimpleListFilter):
    title = "aktivní členství"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return (
            ("1", "ano"),
            ("0", "ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "1":
            return queryset.active()
        if self.value() == "0":
            return queryset.not_active()
        return queryset


class TeamFilter(AutocompleteFilter):
    title = "tým"
    field_name = "team"
    autocomplete_url = "admin:team_with_parent_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}
