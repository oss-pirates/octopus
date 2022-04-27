from django.contrib import admin
from django.utils.safestring import mark_safe

from .forms import ApiTokenForm
from .models import ApiToken


@admin.register(ApiToken)
class ApiTokenAdmin(admin.ModelAdmin):
    form = ApiTokenForm
    actions = None
    preserve_filters = True

    list_display = ("name", "created_at", "scopes")

    readonly_fields = ("token", "created_at", "available_scopes")

    def get_fieldsets(self, request, obj=None):
        if obj:
            return [
                (
                    None,
                    {"fields": ("name", "scopes", "available_scopes", "created_at")},
                ),
                (
                    "token",
                    {"fields": ("token",), "classes": ["collapse"]},
                ),
            ]

        return [
            (
                None,
                {"fields": ("name", "scopes", "available_scopes")},
            )
        ]

    @admin.display(description="available scopes")
    def available_scopes(self, obj):
        return mark_safe("<p>" + "<br>".join(ApiToken.SCOPE_CHOICES) + "</p>")
