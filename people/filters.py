from dal_admin_filters import AutocompleteFilter
from django.contrib import admin
from django.db.models import Count, Q

from octopus.utils import RelatedPrefixFieldLookupMixin
from organization.models import Team

from .models import Person, ProblemTag

NONE = "none"
NO_TEAM_LABEL = "bez zařazení"


class RegionListFilter(admin.SimpleListFilter, RelatedPrefixFieldLookupMixin):
    """
    Pokud se má filtr objevit v ModelAdmin, kde se i přes `limit_by_region`
    zobrazuje všechno, tak je třeba nastavit:

        ModelAdmin.show_all_regions = True
    """

    title = "krajské sdružení"
    parameter_name = "region"

    def __init__(self, request, params, model, model_admin):
        self.show_all_regions = getattr(model_admin, "show_all_regions", False)
        super().__init__(request, params, model, model_admin)

    def lookups(self, request, model_admin):
        config = request.user.get_active_group_config()

        if not self.show_all_regions and config.limit_by_region:
            choices = config.get_user_regions(request.user).values_list("id", "name")
            return choices if len(choices) > 1 else []

        if not self.show_all_regions and config.limit_by_district:
            return []

        choices = Team.objects.filter(type=Team.KS).values_list("id", "name")
        return list(choices) + [(NONE, NO_TEAM_LABEL)]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(self.field_lookup("region_id__isnull", True))
            return queryset.filter(self.field_lookup("region_id", self.value()))
        return queryset


class PersonRegionListFilter(RegionListFilter):
    related_prefix = "person"


class DistrictListFilter(admin.SimpleListFilter, RelatedPrefixFieldLookupMixin):
    """
    Pokud se má filtr objevit v ModelAdmin, kde se i přes `limit_by_district`
    zobrazuje celý region, tak je třeba nastavit:

        ModelAdmin.show_whole_region = True
    """

    title = "místní sdružení"
    parameter_name = "district"

    def __init__(self, request, params, model, model_admin):
        self.show_whole_region = getattr(model_admin, "show_whole_region", False)
        self.show_all_regions = getattr(model_admin, "show_all_regions", False)
        super().__init__(request, params, model, model_admin)

    def lookups(self, request, model_admin):
        config = request.user.get_active_group_config()

        if not self.show_whole_region and config.limit_by_district:
            choices = config.get_user_districts(request.user).values_list("id", "name")
            return choices if len(choices) > 1 else []

        choices = None

        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(type=Team.MS, parent_id=region_id)

        elif not self.show_all_regions:
            if config.limit_by_region:
                regions = config.get_user_regions(request.user)
                if len(regions) == 1:
                    choices = Team.objects.filter(type=Team.MS, parent=regions[0])

            elif self.show_whole_region and config.limit_by_district:
                regions = [t.parent for t in config.get_user_districts(request.user)]
                if len(regions) == 1:
                    choices = Team.objects.filter(type=Team.MS, parent=regions[0])

        if choices:
            return list(choices.values_list("id", "name")) + [(NONE, NO_TEAM_LABEL)]

        return []

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(self.field_lookup("district_id__isnull", True))
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(self.field_lookup("district_id", self.value()))
        return queryset


class PersonDistrictListFilter(DistrictListFilter):
    related_prefix = "person"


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


class ProblemTagListFilter(admin.SimpleListFilter):
    title = "problém"
    parameter_name = "problem_tag"
    template = "admin_interface/dropdown_filter.html"

    def get_tags(self):
        return ProblemTag.objects.annotate(count=Count("person")).filter(count__gt=0)

    def lookups(self, request, model_admin):
        return [(t.slug, f"{t.name} ({t.count})") for t in self.get_tags()]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(problem_tags__slug__exact=self.value())
        return queryset


class MemberProblemTagListFilter(ProblemTagListFilter):
    def get_tags(self):
        return ProblemTag.objects.annotate(
            count=Count(
                "person",
                filter=Q(person__status__in=[Person.MEMBER, Person.SUSPENDED_MEMBER]),
            )
        ).filter(count__gt=0)


class SupporterProblemTagListFilter(ProblemTagListFilter):
    def get_tags(self):
        return ProblemTag.objects.annotate(
            count=Count(
                "person",
                filter=Q(
                    person__status__in=[Person.SUPPORTER, Person.SUSPENDED_SUPPORTER]
                ),
            )
        ).filter(count__gt=0)


class HasZulipListFilter(admin.SimpleListFilter):
    title = "má účet v Zulipu"
    parameter_name = "has_zulip"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(zulip_id=None)
        if self.value() == "no":
            return queryset.filter(zulip_id=None)
        return queryset


class PersonAutocompleteFilter(AutocompleteFilter):
    title = "osoba"
    field_name = "person"
    autocomplete_url = "admin:person_with_team_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}
