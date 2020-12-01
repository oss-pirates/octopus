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


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = (
        "team",
        "role",
        "person",
    )
