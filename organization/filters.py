from dal_admin_filters import AutocompleteFilter

from octopus.utils import (
    DefaultNoRadioListFilter,
    DefaultYesRadioListFilter,
    RadioListFilter,
)
from people.filters import DistrictListFilter, RegionListFilter
from users.utils import get_user_admined_team_ids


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


class UserAdminedTeamsFilter(RadioListFilter):
    title = "mnou spravované týmy"
    parameter_name = "user_admined"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(id__in=get_user_admined_team_ids(request.user))
        if self.value() == "no":
            return queryset.exclude(id__in=get_user_admined_team_ids(request.user))
        return queryset


class UserAdminedRelatedTeamsFilter(RadioListFilter):
    title = "mnou spravované týmy"
    parameter_name = "user_admined"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(team_id__in=get_user_admined_team_ids(request.user))
        if self.value() == "no":
            return queryset.exclude(team_id__in=get_user_admined_team_ids(request.user))
        return queryset
