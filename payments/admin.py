from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import Color, ColoredStatusMixin, PersonLinkMixin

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
    list_filter = ("status", "is_paired_automatically")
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
                    "amount",
                    "currency",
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
