from dal_admin_filters import AutocompleteFilter
from django.db.models import Q

from octopus.utils import RadioListFilter
from organization.models import Team
from people.filters import NONE, DistrictListFilter, RegionListFilter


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
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__region_id__isnull=True)
            return queryset.filter(team__region_id=self.value())
        return queryset


class TeamDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__district_id__isnull=True)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team__district_id=self.value())
        return queryset
