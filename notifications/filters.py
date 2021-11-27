from django.contrib import admin
from django.db.models import Q

from people.filters import NONE, DistrictListFilter, RegionListFilter


class NotificationRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(
                    person__region_id__isnull=True, team__region_id__isnull=True
                )
            return queryset.filter(
                Q(person__region_id=self.value()) | Q(team__region_id=self.value())
            )
        return queryset


class NotificationDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(
                    person__district_id__isnull=True, team__district_id__isnull=True
                )
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(
                    Q(person__district_id=self.value())
                    | Q(team__district_id=self.value())
                )
        return queryset


class TargetListFilter(admin.SimpleListFilter):
    title = "pro"
    parameter_name = "target"

    def lookups(self, request, model_admin):
        return (("person", "osoba"), ("team", "tým"))

    def queryset(self, request, queryset):
        if self.value() == "person":
            return queryset.exclude(person_id__isnull=True)
        if self.value() == "team":
            return queryset.exclude(team_id__isnull=True)
        return queryset
