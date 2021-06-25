from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from people.models import Person

from .models import Team, TeamMembership


class TeamMembershipAddInline(admin.TabularInline):
    """
    Inline pro přidávání osob do týmů.
    """

    model = TeamMembership
    verbose_name_plural = "přidání členů týmu"
    extra = 0
    ordering = Person.get_related_ordering()
    fields = ("role", "person")
    autocomplete_fields = ("person",)

    def get_formset(self, request, obj=None, **kwargs):
        # potřebujeme si uložit `obj` např. pro `formfield_for_choice_field`
        self._parent_obj = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "role":
            kwargs["choices"] = self._parent_obj.available_roles.items()
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_queryset(self, request):
        return TeamMembership.objects.none()


class TeamMembershipReadInline(admin.TabularInline):
    """
    Inline pro zobrazení osob v týmech. Je oddělený od přidávání, protože to
    nelze kombinovat s custom metodami jako `role_display` a `person_link`.
    """

    model = TeamMembership
    verbose_name_plural = "členové týmu"
    ordering = Person.get_related_ordering()

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        if obj.type_config.auto_members:
            return False
        return super().has_delete_permission(request, obj)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("person", "team")

    def get_fields(self, request, obj=None):
        if obj.type_config.suspendable:
            return ("role_display", "person_link", "is_suspended")
        return ("role_display", "person_link")

    def get_readonly_fields(self, request, obj=None):
        return self.get_fields(request, obj)

    def role_display(self, obj):
        return obj.get_role_display()

    role_display.short_description = "role"

    def person_link(self, obj):
        url = reverse("admin:people_person_change", args=(obj.person.id,))
        return format_html('<a href="{}">{}</a>', url, obj.person)

    person_link.short_description = "osoba"


class ChildTeamsInline(admin.TabularInline):
    model = Team
    verbose_name_plural = "podřazené týmy"
    extra = 0
    fields = ("change_link", "type", "is_terminated")

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return self.get_fields(request, obj)
