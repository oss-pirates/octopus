from octopus.utils import RadioListFilter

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
                status=VerificationApplication.NEW,
                new_supporter_applications_count=0,
                new_membership_applications_count=0,
            )
        if self.value() == "0":
            return queryset.exclude(
                new_supporter_applications_count=0, new_membership_applications_count=0
            )
        return queryset
