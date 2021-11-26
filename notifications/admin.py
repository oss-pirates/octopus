from datetime import date, timedelta

import bleach
from django.contrib import admin
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from people.search import related_person_search

from .models import EmailTemplate, Notification

BODY_ALLOWED_TAGS = bleach.sanitizer.ALLOWED_TAGS + [
    "br",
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
    actions = None
    list_display = ("type", "format")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("type", "subject", "target", "created_at", "sent_at")
    list_display_links = ("subject",)
    list_filter = (("created_at", DateRangeFilter), "type")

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
        "is_html",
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
        config = request.user.get_active_group_config()
        if config.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=config.get_user_regions(request.user))
        if config.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=config.get_user_districts(request.user))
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
        if obj.is_html:
            return mark_safe(
                bleach.clean(
                    obj.body, tags=BODY_ALLOWED_TAGS, attributes=BODY_ALLOWED_ATTRIBUTES
                )
            )
        return obj.body
