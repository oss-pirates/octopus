from django.contrib import admin
from django.shortcuts import redirect

from octopus.utils import ReadonlyAltFieldsMixin

from .filters import (
    AuthorFilter,
    CommentDistrictListFilter,
    CommentRegionListFilter,
    ContentTypeFilter,
)
from .forms import CommentForm
from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin, ReadonlyAltFieldsMixin):
    form = CommentForm
    actions = None
    preserve_filters = True

    list_display = (
        "created_at",
        "author_info",
        "content_object_change_link",
        "text_preview",
    )

    list_filter = (
        ContentTypeFilter,
        AuthorFilter,
        CommentRegionListFilter,
        CommentDistrictListFilter,
    )

    fields = (
        "author_info",
        "content_object_change_link",
        "text",
        "created_at",
        "changed_at",
    )

    readonly_fields = (
        "author_info",
        "content_object_change_link",
        "created_at",
        "changed_at",
    )

    readonly_fields_alts = (("text", "text_html"),)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("content_type", "author").prefetch_related(
            "content_object"
        )

    def has_change_permission(self, request, obj=None):
        return bool(obj and obj.can_change(request.user))

    def has_delete_permission(self, request, obj=None):
        return self.has_change_permission(request, obj)

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        return self.replace_readonly_alts_in_fields(request, fields, obj)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if not self.has_change_permission(request, obj):
            fields.append("text")
        return fields

    def response_change(self, request, obj):
        response = super().response_change(request, obj)
        if "_save" in request.POST and "next" in request.GET:
            return redirect(request.GET.get("next"))
        return response
