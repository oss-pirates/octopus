from dal_admin_filters import AutocompleteFilter

from octopus.utils import RadioListFilter
from people.filters import DistrictListFilter, RegionListFilter


class ActiveMembershipFilter(RadioListFilter):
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
