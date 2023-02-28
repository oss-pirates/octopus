from datetime import date, timedelta

import bleach
from django.contrib import admin
from django.db.models import Q
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from people.search import related_person_search

from .filters import (
    NotificationDistrictListFilter,
    NotificationRegionListFilter,
    TargetListFilter,
)
from .forms import EmailTemplateForm
from .models import EmailAccount, EmailTemplate, Notification

BODY_ALLOWED_TAGS = list(bleach.sanitizer.ALLOWED_TAGS) + [
    "p",
    "br",
    "em",
    "strong",
    "table",
    "tr",
    "th",
    "td",
    "thead",
    "tbody",
]
BODY_ALLOWED_ATTRIBUTES = {
    **bleach.sanitizer.ALLOWED_ATTRIBUTES,
    "table": ["cellspacing", "cellpadding", "border"],
}


@admin.register(EmailTemplate)
class EmailTemplateAdmin(SimpleHistoryAdmin):
    form = EmailTemplateForm
    actions = None
    list_display = ("type",)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("type", "subject", "target", "created_at", "sent_at")
    list_display_links = ("subject",)
    list_filter = (
        ("created_at", DateRangeFilter),
        "type",
        TargetListFilter,
        NotificationRegionListFilter,
        NotificationDistrictListFilter,
    )

    search_fields = (
        "subject",
        "recipient",
        "copy_recipient",
        "hidden_recipient",
        "team__name",
    )

    fields = (
        "type",
        "subject",
        "target",
        "recipient",
        "copy_recipient",
        "hidden_recipient",
        "created_at",
        "sent_at",
        "body_render",
        "mark",
    )

    def get_search_results(self, request, queryset, search_term):
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= related_person_search(queryset.all(), search_term)
        return qs, may_have_duplicates

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.select_related("person", "team")
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(Q(person__region__in=regions) | Q(team__region__in=regions))
        if gconfig.limit_view_by_district(self.model):
            districts = request.user.get_active_districts()
            qs = qs.filter(
                Q(person__district__in=districts) | Q(team__district__in=districts)
            )
        return qs

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    @admin.display(description="pro")
    def target(self, obj):
        if obj.person:
            return obj.person.change_link()
        if obj.team:
            return obj.team.change_link()
        return "-"

    @admin.display(description="obsah")
    def body_render(self, obj):
        return mark_safe(
            bleach.clean(
                obj.body, tags=BODY_ALLOWED_TAGS, attributes=BODY_ALLOWED_ATTRIBUTES
            )
        )


@admin.register(EmailAccount)
class EmailAccountAdmin(admin.ModelAdmin):
    actions = None
    list_display = ("email",)
    readonly_fields = ("reset_password_link", "create_password_info")

    def get_fields(self, request, obj=None):
        if obj:
            return ["email", "reset_password_link"]
        return ["email", "create_password_info"]

    @admin.display(description="SMTP heslo")
    def create_password_info(self, obj):
        return "Bude vygenerováno nefunkční heslo. Funkční lze vygenerovat po uložení."

    @admin.display(description="SMTP heslo")
    def reset_password_link(self, obj):
        return format_html(
            '<a href="{}">vygenerovat nové heslo</a>',
            reverse("admin:email_account_smtp_reset", args=(obj.id,)),
        )
