from django.db.models import Q

from people.filters import NONE, DistrictListFilter, RegionListFilter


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
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team_id=self.value())
        return queryset
