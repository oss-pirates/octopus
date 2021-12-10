import locale
from datetime import date, timedelta

from django.contrib import admin
from django.db import models
from django.db.models import F
from django.forms import TextInput
from django.templatetags.static import static
from django.utils.html import format_html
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

from .filters import PaymentStatusListFilter
from .forms import HistoryPaymentForm
from .models import Payment, TeamPaymentsSummaryProxy
from .utils import payments_sum

locale.setlocale(locale.LC_ALL, "")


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
        "note",
    ]

    formfield_overrides = {
        models.CharField: {"widget": TextInput(attrs={"class": "wide-input"})},
    }

    def get_search_results(self, request, queryset, search_term):
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= related_person_search(queryset.all(), search_term)
        return qs, may_have_duplicates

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

        if request.user.has_perm("payments.can_pair_payments"):
            if Payment.objects.filter(id=object_id, status=Payment.NEW).exists():
                extra_context["show_pairing_button"] = True

            if Payment.objects.filter(
                id=object_id,
                status__in=[Payment.NEW, Payment.REPEATED, Payment.INSUFFICIENT],
            ).exists():
                extra_context["show_return_button"] = True
                extra_context["show_ignore_button"] = True

        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )

    @admin.display(description="")
    def person_search_icon(self, obj):
        if obj.person:
            qs = self.request.GET.copy()
            qs["person__id__exact"] = obj.person.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""


class TeamPaymentsSummaryResource(resources.ModelResource):
    region_name = resources.Field(
        attribute="region_name", column_name="krajské sdružení"
    )
    payments_2022 = resources.Field(attribute="payments_2022", column_name="2022")
    payments_2021 = resources.Field(attribute="payments_2021", column_name="2021")
    payments_2020 = resources.Field(attribute="payments_2020", column_name="2020")
    payments_2019 = resources.Field(attribute="payments_2019", column_name="2019")
    payments_2018 = resources.Field(attribute="payments_2018", column_name="2018")

    class Meta:
        model = TeamPaymentsSummaryProxy
        fields = (
            "region_name",
            "payments_2022",
            "payments_2021",
            "payments_2020",
            "payments_2019",
            "payments_2018",
        )
        export_order = (
            "region_name",
            "payments_2022",
            "payments_2021",
            "payments_2020",
            "payments_2019",
            "payments_2018",
        )


@admin.register(TeamPaymentsSummaryProxy)
class TeamPaymentsSummaryAdmin(ExportMixin, SimpleHistoryAdmin):
    change_list_template = "admin/team_payments_summary_change_list.html"
    actions = None
    preserve_filters = True
    resource_class = TeamPaymentsSummaryResource

    list_display = (
        "region_name",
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
            qs.filter(type=Team.KF)
            .annotate(
                region_name=F("region__name"),
                payments_2018=payments_sum(2018),
                payments_2019=payments_sum(2019),
                payments_2020=payments_sum(2020),
                payments_2021=payments_sum(2021),
                payments_2022=payments_sum(2022),
            )
            .order_by("region_name")
            .only("pk")
        )

    @admin.display(description="krajské sdružení")
    def region_name(self, obj):
        return obj.region_name

    @admin.display(description="2018")
    def payments_2018(self, obj):
        return locale.currency(obj.payments_2018, grouping=True)

    @admin.display(description="2019")
    def payments_2019(self, obj):
        return locale.currency(obj.payments_2019, grouping=True)

    @admin.display(description="2020")
    def payments_2020(self, obj):
        return locale.currency(obj.payments_2020, grouping=True)

    @admin.display(description="2021")
    def payments_2021(self, obj):
        return locale.currency(obj.payments_2021, grouping=True)

    @admin.display(description="2022")
    def payments_2022(self, obj):
        return locale.currency(obj.payments_2022, grouping=True)
