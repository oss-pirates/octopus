from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from octopus.utils import PersonExtrasMixin
from people.models import Person

from .models import GroupMembership, Team, TeamMembership


class TeamMembershipReadInline(admin.TabularInline, PersonExtrasMixin):
    """
    Inline pro zobrazení osob v týmech. Je oddělený od přidávání, protože to
    nelze kombinovat s custom metodami jako `role_display` a `person_link`.
    """

    model = TeamMembership
    verbose_name_plural = "aktivní členové týmu"
    ordering = Person.get_related_ordering()

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.active().select_related("person", "team").order_by("role_order")

    def get_fields(self, request, obj=None):
        fields = ["get_role_display", "person_link", "started_at"]
        if obj.type_config.expected_end:
            fields += ["expected_end_at"]
        if not obj.type_config.auto_members:
            fields += ["note"]
        if obj.type_config.suspendable:
            fields += ["is_suspended_alt"]
        return fields + ["detail_link"]

    def get_readonly_fields(self, request, obj=None):
        return self.get_fields(request, obj)

    @admin.display(description="detail")
    def detail_link(self, obj):
        url = reverse("admin:organization_teammembership_change", args=(obj.id,))
        return format_html('<a href="{}">detail</a>', url)


class ChildTeamsInline(admin.TabularInline):
    model = Team
    verbose_name_plural = "podřazené týmy"
    extra = 0
    fields = ("change_link", "type")
    fk_name = "parent"

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.live()

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return self.get_fields(request, obj)


class GroupMembershipReadInline(admin.TabularInline, PersonExtrasMixin):
    """
    Inline pro zobrazení osob ve skupinách. Je oddělený od přidávání, protože to
    nelze kombinovat s custom metodami jako `role_display` a `person_link`.
    """

    model = GroupMembership
    verbose_name_plural = "členové skupiny"
    ordering = Person.get_related_ordering()
    fields = ["person_link", "is_auto", "team_membership_link", "note", "detail_link"]
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            "person",
            "group",
            "team_membership",
            "team_membership__team",
            "team_membership__person",
        )

    @admin.display(description="detail")
    def detail_link(self, obj):
        url = reverse("admin:organization_groupmembership_change", args=(obj.id,))
        return format_html('<a href="{}">detail</a>', url)
