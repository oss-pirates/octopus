from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin

from .models import Verification

STATUS_COLORS = {
    Verification.NEW: "EE8800",
    Verification.APPROVED: "008800",
    Verification.CANCELLED: "888888",
}


@admin.register(Verification)
class VerificationAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True
    history_list_display = ("colored_status",)
    list_display = (
        "process_link",
        "colored_status",
        "person",
        "created_by",
        "approved_by",
        "created_at",
        "changed_at",
    )
    list_display_links = None
    list_filter = ("status",)
    fields = (
        "colored_status",
        "created_by",
        "created_at",
        "person_link",
        "approved_by",
        "changed_at",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()
        if config.limit_by_region:
            qs = qs.filter(person__region__in=config.get_user_regions(request.user))
        if config.limit_by_district:
            qs = qs.filter(person__district__in=config.get_user_districts(request.user))
        return qs

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        config = request.user.get_active_group_config()
        return config.filter_fields(self.model, fields)

    def get_readonly_fields(self, request, obj=None):
        config = request.user.get_active_group_config()
        return config.get_readonly_fields(self.model)

    def colored_status(self, obj):
        return format_html(
            '<span style="color: #{};">{}</span>',
            STATUS_COLORS[obj.status],
            obj.get_status_display(),
        )

    colored_status.short_description = "status"
    colored_status.admin_order_field = "status"

    def process_link(self, obj):
        if obj.status == Verification.NEW:
            return format_html(
                '<a href="{}">ověřit</a>',
                reverse("admin:verification_process", args=(obj.id,)),
            )
        return "-"

    process_link.short_description = "akce"

    def person_link(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse("admin:people_person_change", args=(obj.person.id,)),
            obj.person,
        )

    person_link.short_description = "Osoba"
