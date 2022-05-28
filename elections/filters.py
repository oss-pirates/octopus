from dal_admin_filters import AutocompleteFilter
from django.db.models import Q

from octopus.utils import RadioListFilter
from organization.models import Team
from people.filters import NONE, DistrictListFilter, RegionListFilter


# TODO refactor this copy & paste from ApplicationRegionListFilter
class CandidateListRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            return queryset.filter(
                Q(team_id=self.value()) | Q(team__region_id=self.value())
            )
        return queryset


# TODO refactor this copy & paste from ApplicationDistrictListFilter
class CandidateListDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__type=Team.Type.KS)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team_id=self.value())
        return queryset


class CandidateRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(candidates_list__team_id__isnull=True)
            return queryset.filter(
                Q(candidates_list__team_id=self.value())
                | Q(candidates_list__team__region_id=self.value())
            )
        return queryset


class CandidateDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(candidates_list__team__type=Team.Type.KS)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(candidates_list__team_id=self.value())
        return queryset


class CandidatesListAutocompleteFilter(AutocompleteFilter):
    title = "kandidátní listina"
    field_name = "candidates_list"
    autocomplete_url = "admin:candidates_list_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class ChecksOkListFilter(RadioListFilter):
    title = "volební dohled v pořádku"
    parameter_name = "checks_ok"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(checks_ok=True)
        if self.value() == "no":
            return queryset.filter(checks_ok=False)
        return queryset


class DeclarationFileExistsListFilter(RadioListFilter):
    title = "scan prohlášení nahrán"
    parameter_name = "declaration_file_exists"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(declaration_file=None).exclude(declaration_file="")
        if self.value() == "no":
            return queryset.filter(Q(declaration_file=None) | Q(declaration_file=""))
        return queryset
