from django.contrib import admin

from organization.models import Team

from .models import Person

NONE = "none"
NO_TEAM_LABEL = "bez zařazení"


class RegionListFilter(admin.SimpleListFilter):
    title = "krajské sdružení"
    parameter_name = "region"

    def lookups(self, request, model_admin):
        config = request.user.get_active_group_config()

        if config.limit_by_region:
            choices = [(t.id, t.name) for t in config.get_user_regions(request.user)]
            return choices if len(choices) > 1 else []

        if config.limit_by_district:
            return []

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
        config = request.user.get_active_group_config()
        if config.limit_by_district:
            return []

        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(
                    type=Team.MS, parent_id=region_id
                ).values_list("id", "name")
                return list(choices) + [(NONE, NO_TEAM_LABEL)]

        elif config.limit_by_region:
            regions = config.get_user_regions(request.user)
            if len(regions) == 1:
                return list(
                    Team.objects.filter(type=Team.MS, parent=regions[0]).values_list(
                        "id", "name"
                    )
                )

        return []

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(district_id__isnull=True)
            # při přepínání region tu zůstane ID district z jiného kraje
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


class PersonEventSyncEventsFilter(admin.SimpleListFilter):
    title = "událost"
    parameter_name = "event"

    def lookups(self, request, model_admin):
        return [
            ch
            for ch in model_admin.model.EVENT_CHOICES
            if ch[0] in model_admin.FILTER_EVENTS
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(event=self.value())
        return queryset
