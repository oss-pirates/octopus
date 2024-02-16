from dal_admin_filters import AutocompleteFilter
from django.contrib import admin
from django.contrib.postgres.lookups import Unaccent
from django.db.models import Count, Q

from octopus.utils import (
    DefaultNoRadioListFilter,
    DefaultYesRadioListFilter,
    RadioListFilter,
    RelatedPrefixFieldLookupMixin,
    TagListFilter,
)
from organization.models import Team

from .models import InterestTag, NalodeniTag, Person, ProblemTag, SkillTag

NONE = "none"
NO_TEAM_LABEL = "bez zařazení"


class RegionListFilter(admin.SimpleListFilter, RelatedPrefixFieldLookupMixin):
    title = "krajské sdružení"
    parameter_name = "region"
    include_self = False

    def __init__(self, request, params, model, model_admin):
        self.model = model
        super().__init__(request, params, model, model_admin)

    def lookups(self, request, model_admin):
        gconfig = request.user.get_active_group_config()

        if gconfig.limit_view_by_region(self.model):
            choices = request.user.get_active_regions().values_list("id", "name")
            return choices if len(choices) > 1 else []

        if gconfig.limit_view_by_district(self.model):
            return []

        choices = Team.objects.filter(type=Team.Type.KS).values_list("id", "name")
        return list(choices) + [(NONE, NO_TEAM_LABEL)]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(self.field_lookup("region_id__isnull", True))
            condition = self.field_lookup("region_id", self.value())
            if self.include_self and not self.related_prefix:
                condition |= Q(id=self.value())
            if self.include_self and self.related_prefix:
                condition |= Q(**{f"{self.related_prefix}_id": self.value()})
            return queryset.filter(condition)
        return queryset


class PersonRegionListFilter(RegionListFilter):
    related_prefix = "person"


class DistrictListFilter(admin.SimpleListFilter, RelatedPrefixFieldLookupMixin):
    title = "místní sdružení"
    parameter_name = "district"

    def __init__(self, request, params, model, model_admin):
        self.model = model
        super().__init__(request, params, model, model_admin)

    def lookups(self, request, model_admin):
        gconfig = request.user.get_active_group_config()
        choices = None

        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(type=Team.Type.MS, region_id=region_id)

        if gconfig.limit_view_by_region(self.model):
            regions = request.user.get_active_regions()
            if len(regions) == 1:
                choices = Team.objects.filter(type=Team.Type.MS, region=regions[0])

        if gconfig.limit_view_by_district(self.model):
            districts = request.user.get_active_districts()
            choices = districts if len(districts) > 1 else None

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
            (Person.Status.MEMBER.value, Person.Status.MEMBER.label),
            (
                Person.Status.SUSPENDED_MEMBER.value,
                Person.Status.SUSPENDED_MEMBER.label,
            ),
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
            (Person.Status.SUPPORTER.value, Person.Status.SUPPORTER.label),
            (
                Person.Status.SUSPENDED_SUPPORTER.value,
                Person.Status.SUSPENDED_SUPPORTER.label,
            ),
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
            for ch in model_admin.model.Event.choices
            if ch[0] in model_admin.FILTER_EVENTS
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(event=self.value())
        return queryset


class ProblemTagListFilter(TagListFilter):
    title = "administrativní problém"
    model = ProblemTag
    parameter_name = "problem_tag"

    def get_tags(self):
        return super().get_tags().filter(count__gt=0)


class InterestTagListFilter(TagListFilter):
    title = "zájmy"
    model = InterestTag
    parameter_name = "interest_tag"


class SkillTagListFilter(TagListFilter):
    title = "dovednosti"
    model = SkillTag
    parameter_name = "skill_tag"


class NalodeniTagListFilter(TagListFilter):
    title = "tagy z nalodění"
    model = NalodeniTag
    parameter_name = "nalodeni_tag"


class MemberProblemTagListFilter(ProblemTagListFilter):
    count_filter = Q(
        person__status__in=[Person.Status.MEMBER, Person.Status.SUSPENDED_MEMBER]
    )


class SupporterProblemTagListFilter(ProblemTagListFilter):
    count_filter = Q(
        person__status__in=[Person.Status.SUPPORTER, Person.Status.SUSPENDED_SUPPORTER]
    )


class HasZulipListFilter(RadioListFilter):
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


class IsGuestMemberListFilter(RadioListFilter):
    title = "hostující člen"
    parameter_name = "is_guest_member"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(guest_team_id=None)
        if self.value() == "no":
            return queryset.filter(guest_team_id=None)
        return queryset


class PersonAutocompleteFilter(AutocompleteFilter):
    title = "osoba"
    field_name = "person"
    autocomplete_url = "admin:person_with_team_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


class RegistrationFinishedFilter(DefaultYesRadioListFilter):
    title = "dokončená registrace"
    parameter_name = "registration_finished"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "no":
            return queryset.filter(registration__is_finished=False)
        return queryset.filter(
            Q(registration__is_finished=True) | Q(registration__isnull=True)
        )


class IsActiveFilter(DefaultYesRadioListFilter):
    title = "aktivní účet"
    parameter_name = "is_active"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "no":
            return queryset.filter(is_active=False)
        return queryset.filter(is_active=True)


class IsProcessedFilter(DefaultNoRadioListFilter):
    title = "zpracována"
    parameter_name = "is_processed"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "yes":
            return queryset.filter(is_processed=True)
        return queryset.filter(is_processed=False)
