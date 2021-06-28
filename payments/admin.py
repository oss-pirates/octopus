from datetime import date, timedelta

from django.contrib import admin
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import Color, ColoredStatusMixin, PersonLinkMixin
from people.search import RELATED_PERSON_SEARCH_FIELDS

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(SimpleHistoryAdmin, PersonLinkMixin, ColoredStatusMixin):
    STATUS_COLORS = {
        Payment.NEW: Color.ORANGE,
        Payment.PAIRED: Color.GREEN,
        Payment.INSUFFICIENT: Color.RED,
        Payment.RETURNED: Color.PURPLE,
        Payment.OUTGOING: Color.GREY,
    }

    change_form_template = "admin/payment_change_form.html"

    actions = None
    preserve_filters = True

    list_display = (
        "date",
        "transaction_id",
        "colored_status",
        "amount",
        "currency",
        "variable_symbol",
        "specific_symbol",
        "person_link",
        "created_at",
        "is_paired_automatically",
    )
    list_display_links = ("transaction_id",)
    list_select_related = ("person",)
    list_filter = (("date", DateRangeFilter), "status", "is_paired_automatically")
    search_fields = RELATED_PERSON_SEARCH_FIELDS + [
        "transaction_id__exact",
        "variable_symbol__exact",
        "specific_symbol__exact",
        "account_number_full__exact",
        "recipient_message",
        "account_name",
        "bank_name",
        "user_identification",
        "comment",
        "specification",
        "executor",
        "reference",
    ]

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "transaction_id",
                    "colored_status",
                    "person_link",
                    "is_paired_automatically",
                )
            },
        ),
        (
            "info o platbě",
            {
                "fields": (
                    "date",
                    "amount_with_currency",
                    "variable_symbol",
                    "specific_symbol",
                    "recipient_message",
                )
            },
        ),
        (
            "info o účtu",
            {
                "fields": (
                    "account_number_full",
                    "account_name",
                    "bank_name",
                    "user_identification",
                )
            },
        ),
        (
            "ostatní",
            {
                "fields": (
                    "type",
                    "comment",
                    "instruction_id",
                    "specification",
                    "executor",
                    "bic",
                    "reference",
                    "constant_symbol",
                    "created_at",
                )
            },
        ),
    )

    def get_rangefilter_date_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context["show_pairing_button"] = False
        if request.user.has_perm("payments.can_pair_payments"):
            if Payment.objects.filter(id=object_id, status=Payment.NEW).exists():
                extra_context["show_pairing_button"] = True
        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )
