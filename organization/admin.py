from django.contrib import admin
from django.db.models import Count

from .inlines import TeamMembershipInline
from .models import Team, TeamMembership


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True
    list_display = ("name", "type", "members_count")
    list_display_links = ("name",)
    list_filter = ("level", "type")
    search_fields = ("name",)
    readonly_fields = ("members_count", "level")
    fields = (
        "name",
        "shortcut",
        "type",
        "parent",
        "level",
        "people_db_id",
        "members_count",
    )
    inlines = (TeamMembershipInline,)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(members_count=Count("teammembership__person", distinct=True))

    def members_count(self, obj):
        return obj.members_count

    members_count.short_description = "osob v týmu"
    members_count.admin_order_field = "members_count"
