from django.db.models import Q

from octopus.utils import RadioListFilter
from organization.models import Team
from people.filters import NONE, DistrictListFilter, RegionListFilter

from .models import VerificationApplication


class IsReadyListFilter(RadioListFilter):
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
                status=VerificationApplication.Status.NEW,
                new_supporter_applications_count=0,
                new_membership_applications_count=0,
            )
        if self.value() == "0":
            return queryset.exclude(
                new_supporter_applications_count=0, new_membership_applications_count=0
            )
        return queryset


class ApplicationRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            return queryset.filter(
                Q(team_id=self.value()) | Q(team__region_id=self.value())
            )
        return queryset


class ApplicationDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__type=Team.Type.KS)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team_id=self.value())
        return queryset


class PersonIsVerifiedFilter(RadioListFilter):
    title = "totožnost ověřena"
    parameter_name = "is_verified"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(person__is_verified=True)
        if self.value() == "no":
            return queryset.filter(person__is_verified=False)
        return queryset


class PersonHasPaymentFilter(RadioListFilter):
    title = "platba"
    parameter_name = "is_paid"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Ano"),
            ("no", "Ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.exclude(person__last_payment=None)
        if self.value() == "no":
            return queryset.filter(person__last_payment=None)
        return queryset
