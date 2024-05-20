from dal_admin_filters import AutocompleteFilter

from octopus.utils import DefaultNoRadioListFilter, DefaultYesRadioListFilter
from people.filters import DistrictListFilter, RegionListFilter


class ActiveMembershipFilter(DefaultYesRadioListFilter):
    title = "aktivní členství"
    parameter_name = "active"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "no":
            return queryset.not_active()
        return queryset.active()


class TeamAutocompleteFilter(AutocompleteFilter):
    title = "tým"
    field_name = "team"
    autocomplete_url = "admin:team_with_parent_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class ParentTeamAutocompleteFilter(AutocompleteFilter):
    title = "nadřazený tým"
    field_name = "parent"
    autocomplete_url = "admin:team_with_parent_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class TeamRegionListFilter(RegionListFilter):
    include_self = True


class TeamDistrictListFilter(DistrictListFilter):
    include_self = True


class RelatedTeamRegionListFilter(RegionListFilter):
    related_prefix = "team"
    include_self = True


class RelatedTeamDistrictListFilter(DistrictListFilter):
    related_prefix = "team"
    include_self = True


class GroupAutocompleteFilter(AutocompleteFilter):
    title = "skupina"
    field_name = "group"
    autocomplete_url = "admin:group_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class GroupConfigAutocompleteFilter(AutocompleteFilter):
    title = "konfigurace"
    field_name = "config"
    autocomplete_url = "admin:group_config_autocomplete"


class IsTerminatedFilter(DefaultNoRadioListFilter):
    title = "zrušený"
    parameter_name = "is_terminated"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "yes":
            return queryset.filter(is_terminated=True)
        return queryset.filter(is_terminated=False)
