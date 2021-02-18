from django.db.models import Q

from people.filters import NONE, RegionListFilter


class VerificationRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(person__region_id__isnull=True)
            return queryset.filter(person__region_id=self.value())
        return queryset


class SupporterApplicationRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            return queryset.filter(
                Q(team_id=self.value()) | Q(team__parent_id=self.value())
            )
        return queryset
