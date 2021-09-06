from datetime import date, timedelta

from django.contrib import admin
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from .models import EmailTemplate, Notification


@admin.register(EmailTemplate)
class EmailTemplateAdmin(SimpleHistoryAdmin):
    actions = None
    list_display = ("type", "format")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("type", "subject", "recipient", "created_at", "sent_at")
    list_display_links = ("subject",)
    list_filter = (("created_at", DateRangeFilter), "type")

    search_fields = ("subject", "recipient")

    fields = (
        "type",
        "subject",
        "recipient",
        "copy_recipient",
        "hidden_recipient",
        "created_at",
        "sent_at",
        "body",
        "is_html",
        "mark",
    )

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)
