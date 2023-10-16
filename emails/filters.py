from django.contrib import admin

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


class ForWhoListFilter(admin.SimpleListFilter):
    title = "pro koho"
    parameter_name = "for_who"

    def lookups(self, request, model_admin):
        return [
            ("person", "osoba"),
            ("group", "skupina"),
            ("system", "systémový účet"),
            ("account", "emailový účet"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "person":
            return queryset.exclude(person=None)
        if self.value() == "group":
            return queryset.exclude(group=None)
        if self.value() == "system":
            return queryset.filter(is_system=True)
        if self.value() == "account":
            return queryset.exclude(account=None)
        return queryset
