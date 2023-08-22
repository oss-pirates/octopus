from octopus.utils import DefaultYesRadioListFilter


class ActiveAccountFilter(DefaultYesRadioListFilter):
    title = "aktivní"
    parameter_name = "active"

    def queryset(self, request, queryset):
        if self.value() == "all":
            return queryset
        if self.value() == "no":
            return queryset.filter(is_active=False)
        return queryset.filter(is_active=True)
