from django.contrib import admin
from django.utils.translation import gettext_lazy as _


class TerminatedFilter(admin.SimpleListFilter):
    title = "zrušený"
    parameter_name = "terminated"

    def lookups(self, request, model_admin):
        return (
            ("all", _("All")),
            ("yes", _("Yes")),
            (None, _("No")),
        )

    def queryset(self, request, queryset):
        if self.value() is None:
            return queryset.filter(is_terminated=False)
        if self.value() == "yes":
            return queryset.filter(is_terminated=True)
        return queryset

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            if lookup is None:
                yield {
                    "selected": self.value() is None,
                    "query_string": changelist.get_query_string(
                        remove=[self.parameter_name]
                    ),
                    "display": title,
                }
            else:
                yield {
                    "selected": self.value() == str(lookup),
                    "query_string": changelist.get_query_string(
                        {self.parameter_name: lookup}
                    ),
                    "display": title,
                }


class ActiveMembershipFilter(admin.SimpleListFilter):
    title = "aktivní"
    parameter_name = "active"

    def lookups(self, request, model_admin):
        return (
            ("1", "ano"),
            ("0", "ne"),
        )

    def queryset(self, request, queryset):
        if self.value() == "1":
            return queryset.active()
        if self.value() == "0":
            return queryset.not_active()
        return queryset
