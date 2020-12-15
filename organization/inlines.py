from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import TeamMembership


class TeamMembershipInline(admin.TabularInline):
    model = TeamMembership
    verbose_name_plural = "členové týmu"
    extra = 0
    ordering = ("person",)
    fields = ("role", "person", "person_link")
    readonly_fields = ("person_link",)
    autocomplete_fields = ("person",)

    # TODO has_add_permission atp. omezit na vedoucí týmu apod.

    def get_formset(self, request, obj=None, **kwargs):
        # potřebujeme si uložit `obj` např. pro `formfield_for_choice_field`
        self._parent_obj = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "role":
            kwargs["choices"] = self._parent_obj.available_roles.items()
        return super().formfield_for_choice_field(db_field, request, **kwargs)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("person", "team")

    def person_link(self, obj):
        url = reverse("admin:people_person_change", args=(obj.person.id,))
        return format_html('<a href="{}">ID {}</a>', url, obj.id)

    person_link.short_description = "detail"
