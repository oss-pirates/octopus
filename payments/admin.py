from datetime import date, timedelta

from django.contrib import admin
from django.db import models
from django.db.models import F
from django.forms import TextInput
from import_export import resources
from import_export.admin import ExportMixin
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import PersonExtrasMixin, RadioBooleanListFilter
from organization.models import Team
from people.filters import (
    PersonAutocompleteFilter,
    PersonDistrictListFilter,
    PersonRegionListFilter,
)
from people.search import related_person_search
from shared.search import search

from .filters import PaymentStatusListFilter
from .forms import HistoryPaymentForm
from .models import Payment, TeamPaymentsSummaryProxy
from .utils import payments_sum


@admin.register(Payment)
class PaymentAdmin(SimpleHistoryAdmin, PersonExtrasMixin):
    change_form_template = "admin/payment_change_form.html"
    form = HistoryPaymentForm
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
        "person_search_icon",
        "created_at",
        "is_paired_automatically",
    )

    list_display_links = ("transaction_id",)

    list_select_related = ("person",)

    list_filter = (
        ("date", DateRangeFilter),
        PersonAutocompleteFilter,
        PaymentStatusListFilter,
        ("is_paired_automatically", RadioBooleanListFilter),
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "transaction_id",
                    "colored_status",
                    "person_link",
                    "is_paired_automatically",
                    "note",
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
        (
            "historie úprav",
            {"fields": ("history_change_reason",)},
        ),
    )

    search_fields = [
        "transaction_id",
        "variable_symbol",
        "specific_symbol",
        "account_number_full",
        "recipient_message",
        "account_name",
        "bank_name",
        "user_identification",
        "comment",
        "specification",
        "executor",
        "reference",
        "note",
    ]
    exact_search_fields = [
        "transaction_id",
        "variable_symbol",
        "specific_symbol",
        "account_number_full",
    ]

    formfield_overrides = {
        models.CharField: {"widget": TextInput(attrs={"class": "wide-input"})},
    }

    def get_search_results(self, request, queryset, search_term):
        qs = search(
            queryset.all(), search_term, self.search_fields, self.exact_search_fields
        )
        qs |= related_person_search(queryset.all(), search_term)
        return qs, True

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        return super().get_queryset(request)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        gconfig = request.user.get_active_group_config()
        return gconfig.filter_fieldsets(self.model, fieldsets)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return gconfig.get_readonly_fields(self.model)

    def get_rangefilter_date_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        extra_context["show_pairing_button"] = False
        extra_context["show_return_button"] = False
        extra_context["show_ignore_button"] = False
        extra_context["show_unpairing_button"] = False

        if request.user.has_perm("payments.can_pair_payments"):
            if Payment.objects.filter(id=object_id, status=Payment.Status.NEW).exists():
                extra_context["show_pairing_button"] = True

            if Payment.objects.filter(
                id=object_id,
                status__in=[
                    Payment.Status.NEW,
                    Payment.Status.REPEATED,
                    Payment.Status.INSUFFICIENT,
                ],
            ).exists():
                extra_context["show_return_button"] = True
                extra_context["show_ignore_button"] = True

            if Payment.objects.filter(
                id=object_id, status=Payment.Status.REPEATED
            ).exists():
                extra_context["show_unpairing_button"] = True

        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )


class TeamPaymentsSummaryResource(resources.ModelResource):
    region_name = resources.Field(
        attribute="region_name", column_name="krajské sdružení"
    )
    payments_2025 = resources.Field(attribute="payments_2025", column_name="2025")
    payments_2024 = resources.Field(attribute="payments_2024", column_name="2024")
    payments_2023 = resources.Field(attribute="payments_2023", column_name="2023")
    payments_2022 = resources.Field(attribute="payments_2022", column_name="2022")
    payments_2021 = resources.Field(attribute="payments_2021", column_name="2021")
    payments_2020 = resources.Field(attribute="payments_2020", column_name="2020")
    payments_2019 = resources.Field(attribute="payments_2019", column_name="2019")
    payments_2018 = resources.Field(attribute="payments_2018", column_name="2018")

    class Meta:
        model = TeamPaymentsSummaryProxy
        fields = (
            "region_name",
            "payments_2025",
            "payments_2024",
            "payments_2023",
            "payments_2022",
            "payments_2021",
            "payments_2020",
            "payments_2019",
            "payments_2018",
        )
        export_order = (
            "region_name",
            "payments_2025",
            "payments_2024",
            "payments_2023",
            "payments_2022",
            "payments_2021",
            "payments_2020",
            "payments_2019",
            "payments_2018",
        )


def format_currency(amount):
    return f"{amount:,} Kč".replace(",", " ")


@admin.register(TeamPaymentsSummaryProxy)
class TeamPaymentsSummaryAdmin(ExportMixin, SimpleHistoryAdmin):
    import_export_change_list_template = "admin/team_payments_summary_change_list.html"
    resource_classes = [TeamPaymentsSummaryResource]
    actions = None
    preserve_filters = True

    list_display = (
        "region_name",
        "payments_2025",
        "payments_2024",
        "payments_2023",
        "payments_2022",
        "payments_2021",
        "payments_2020",
        "payments_2019",
        "payments_2018",
    )

    list_display_links = None

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return (
            qs.filter(type=Team.Type.KF)
            .annotate(
                region_name=F("region__name"),
                payments_2018=payments_sum(2018),
                payments_2019=payments_sum(2019),
                payments_2020=payments_sum(2020),
                payments_2021=payments_sum(2021),
                payments_2022=payments_sum(2022),
                payments_2023=payments_sum(2023),
                payments_2024=payments_sum(2024),
                payments_2025=payments_sum(2025),
            )
            .order_by("region_name")
            .only("pk")
        )

    @admin.display(description="krajské sdružení")
    def region_name(self, obj):
        return obj.region_name

    @admin.display(description="2018")
    def payments_2018(self, obj):
        return format_currency(obj.payments_2018)

    @admin.display(description="2019")
    def payments_2019(self, obj):
        return format_currency(obj.payments_2019)

    @admin.display(description="2020")
    def payments_2020(self, obj):
        return format_currency(obj.payments_2020)

    @admin.display(description="2021")
    def payments_2021(self, obj):
        return format_currency(obj.payments_2021)

    @admin.display(description="2022")
    def payments_2022(self, obj):
        return format_currency(obj.payments_2022)

    @admin.display(description="2023")
    def payments_2023(self, obj):
        return format_currency(obj.payments_2023)

    @admin.display(description="2024")
    def payments_2024(self, obj):
        return format_currency(obj.payments_2024)

    @admin.display(description="2025")
    def payments_2025(self, obj):
        return format_currency(obj.payments_2025)
