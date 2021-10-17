from django.contrib import admin
from django.db.models import Q

from organization.models import Team
from people.filters import NO_TEAM_LABEL, NONE, DistrictListFilter, RegionListFilter

from .models import VerificationApplication


class PersonRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(person__region_id__isnull=True)
            return queryset.filter(person__region_id=self.value())
        return queryset


class TeamRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            return queryset.filter(
                Q(team_id=self.value()) | Q(team__parent_id=self.value())
            )
        return queryset


class TeamDistrictListFilter(DistrictListFilter):
    def lookups(self, request, model_admin):
        config = request.user.get_active_group_config()
        choices = None

        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(type=Team.MS, parent_id=region_id)

        elif config.limit_by_region:
            regions = config.get_user_regions(request.user)
            if len(regions) == 1:
                choices = Team.objects.filter(type=Team.MS, parent=regions[0])

        # u žádostí vidí všichni celé KS, proto vždy přidáváme filtr na MS
        elif config.limit_by_district:
            districts = config.get_user_districts(request.user)
            regions = [d.parent for d in districts]
            choices = Team.objects.filter(type=Team.MS, parent__in=regions)

        if choices:
            return list(choices.values_list("id", "name")) + [(NONE, NO_TEAM_LABEL)]

        return []

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__type=Team.KS)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team_id=self.value())
        return queryset


class IsReadyListFilter(admin.SimpleListFilter):
    title = "ihned"
    parameter_name = "is_ready"

    def lookups(self, request, model_admin):
        return (
            ("1", "ano"),
            ("0", "ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "1":
            return queryset.filter(
                status=VerificationApplication.NEW,
                new_supporter_applications_count=0,
                new_membership_applications_count=0,
            )
        if self.value() == "0":
            return queryset.exclude(
                new_supporter_applications_count=0, new_membership_applications_count=0
            )
        return queryset
