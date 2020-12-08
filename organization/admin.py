from django.contrib import admin

from .models import Team, TeamMembership


@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = (
        "name",
        "type",
    )

    list_display_links = ("name",)

    list_filter = ("level", "type")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = (
        "team",
        "role",
        "person",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
