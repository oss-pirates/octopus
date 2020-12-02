from django.contrib import admin

from organization.models import Team

from .models import Person

NONE = "none"
NO_TEAM_LABEL = "bez zařazení"


class RegionListFilter(admin.SimpleListFilter):
    title = "krajské sdružení"
    parameter_name = "region"

    def lookups(self, request, model_admin):
        choices = Team.objects.filter(type=Team.KS).values_list("id", "name")
        return list(choices) + [(NONE, NO_TEAM_LABEL)]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(region_id__isnull=True)
            return queryset.filter(region_id=self.value())
        return queryset


class DistrictListFilter(admin.SimpleListFilter):
    title = "místní sdružení"
    parameter_name = "district"

    def lookups(self, request, model_admin):
        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(
                    type=Team.MS, parent_id=region_id
                ).values_list("id", "name")
                return list(choices) + [(NONE, NO_TEAM_LABEL)]
        return []

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(district_id__isnull=True)
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(district_id=self.value())
        return queryset


class MemberStatusListFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [
            choice
            for choice in Person.STATUS_CHOICES
            if choice[0] in (Person.MEMBER, Person.SUSPENDED_MEMBER)
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status__exact=self.value())
        return queryset


class SupporterStatusListFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [
            choice
            for choice in Person.STATUS_CHOICES
            if choice[0] in (Person.SUPPORTER, Person.SUSPENDED_SUPPORTER)
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status__exact=self.value())
        return queryset
