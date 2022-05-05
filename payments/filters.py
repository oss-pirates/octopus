from django.contrib import admin

from .models import Payment

NOT_PAIRED = "not_paired"


class PaymentStatusListFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return list(Payment.Status.choices) + [(NOT_PAIRED, "vše kromě sprárovaných")]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NOT_PAIRED:
                return queryset.exclude(status=Payment.Status.PAIRED)
            return queryset.filter(status=self.value())
        return queryset
