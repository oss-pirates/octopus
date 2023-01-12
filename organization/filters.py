from dal_admin_filters import AutocompleteFilter

from octopus.utils import RadioListFilter
from people.filters import DistrictListFilter, RegionListFilter


class ActiveMembershipFilter(RadioListFilter):
    title = "aktivní členství"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return (
            ("all", "vše"),
            (None, "ano"),
            ("no", "ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "no":
            return queryset.not_active()
        return queryset.active()

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            if lookup is None:
                yield {
                    "selected": self.value() is None,
                    "query_string": changelist.get_query_string(
                        remove=[self.parameter_name]
                    ),
                    "display": "ano",
                }
            else:
                yield {
                    "selected": self.value() == str(lookup),
                    "query_string": changelist.get_query_string(
                        {self.parameter_name: lookup}
                    ),
                    "display": title,
                }


class TeamAutocompleteFilter(AutocompleteFilter):
    title = "tým"
    field_name = "team"
    autocomplete_url = "admin:team_with_parent_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class TeamRegionListFilter(RegionListFilter):
    related_prefix = "team"


class TeamDistrictListFilter(DistrictListFilter):
    related_prefix = "team"


class GroupAutocompleteFilter(AutocompleteFilter):
    title = "skupina"
    field_name = "group"
    autocomplete_url = "admin:group_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class GroupConfigAutocompleteFilter(AutocompleteFilter):
    title = "konfigurace"
    field_name = "config"
    autocomplete_url = "admin:group_config_autocomplete"
