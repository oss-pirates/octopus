from django.contrib import admin, messages
from django.db.models import Count, Q
from simple_history.admin import SimpleHistoryAdmin

from .filters import TerminatedFilter
from .forms import HistoryTeamForm
from .inlines import TeamMembershipAddInline, TeamMembershipReadInline
from .models import Team
from .utils import create_default_district_teams


@admin.register(Team)
class TeamAdmin(SimpleHistoryAdmin):
    form = HistoryTeamForm

    actions = None
    preserve_filters = True

    list_display = ("name", "type", "members_count", "is_terminated")
    list_display_links = ("name",)
    list_filter = (TerminatedFilter, "level", "type")
    search_fields = ("name",)

    readonly_fields = ("members_count", "level", "people_db_id")
    autocomplete_fields = ("parent",)
    fields = (
        "parent",
        "type",
        "name",
        "shortcut",
        "level",
        "forum_id",
        "is_terminated",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            members_count=Count(
                "teammembership__person",
                filter=Q(teammembership__is_suspended=False),
                distinct=True,
            )
        ).annotate(
            suspended_count=Count(
                "teammembership__person",
                filter=Q(teammembership__is_suspended=True),
                distinct=True,
            )
        )

    def get_inlines(self, request, obj=None):
        if obj and obj.available_roles and not obj.type_config.hide_members:
            if (
                self.has_change_permission(request, obj)
                and not obj.type_config.auto_members
            ):
                return (TeamMembershipReadInline, TeamMembershipAddInline)
            return (TeamMembershipReadInline,)
        return []

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if obj and obj.type in [Team.KS, Team.MS]:
            fields += ["people_db_id"]
        if obj and obj.available_roles:
            fields += ["members_count"]
        return fields + ["history_change_reason"]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and obj.type == Team.MS:
            create_default_district_teams(obj)
            messages.success(
                request, f"Pod {obj.name} byly vytvořeny podřazené týmy MF, PKS a RegP."
            )

    def members_count(self, obj):
        if obj.available_roles:
            if obj.suspended_count > 0:
                return f"{obj.members_count} (+{obj.suspended_count} poz.)"
            return obj.members_count
        return "-"

    members_count.short_description = "osob v týmu"
    members_count.admin_order_field = "members_count"
