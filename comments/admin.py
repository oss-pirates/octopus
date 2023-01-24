from django.contrib import admin
from django.shortcuts import redirect
from django.templatetags.static import static
from django.utils.html import format_html
from rangefilter.filters import DateRangeFilter

from octopus.utils import PersonExtrasMixin, ReadonlyAltFieldsMixin
from people.filters import (
    PersonAutocompleteFilter,
    PersonDistrictListFilter,
    PersonRegionListFilter,
)

from .filters import (
    CommentAuthorFilter,
    CommentDistrictListFilter,
    CommentRegionListFilter,
    ContentTypeFilter,
    DatedNoteAuthorFilter,
)
from .forms import CommentForm, DatedNoteForm
from .models import Comment, DatedNote


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin, ReadonlyAltFieldsMixin):
    form = CommentForm
    actions = None
    preserve_filters = True

    list_display = (
        "created_at",
        "author_info",
        "author_search_icon",
        "content_object_change_link",
        "text_preview",
    )

    list_filter = (
        ("created_at", DateRangeFilter),
        ContentTypeFilter,
        CommentAuthorFilter,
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
        # save request for building filtering urls
        self.request = request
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

    @admin.display(description="")
    def author_search_icon(self, obj):
        if obj.author:
            qs = self.request.GET.copy()
            qs["author__id__exact"] = obj.author.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""


@admin.register(DatedNote)
class DatedNoteAdmin(admin.ModelAdmin, ReadonlyAltFieldsMixin, PersonExtrasMixin):
    form = DatedNoteForm
    actions = None
    preserve_filters = True

    list_display = (
        "date",
        "author_info",
        "author_search_icon",
        "person_link",
        "person_search_icon",
        "text_preview",
    )

    list_filter = (
        ("date", DateRangeFilter),
        DatedNoteAuthorFilter,
        PersonAutocompleteFilter,
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    readonly_fields = (
        "author_info",
        "person_link",
        "created_at",
        "changed_at",
    )

    list_select_related = ("person", "author")

    readonly_fields_alts = (
        ("text", "text_html"),
        ("person", "person_link"),
    )

    def has_change_permission(self, request, obj=None):
        return bool(obj and obj.can_change(request.user))

    def has_delete_permission(self, request, obj=None):
        return self.has_change_permission(request, obj)

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request

        qs = super().get_queryset(request)
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=request.user.get_active_districts())

        return qs

    def get_fields(self, request, obj=None):
        if obj:
            fields = (
                "date",
                "person",
                "text",
                "author_info",
                "created_at",
                "changed_at",
            )
        else:
            fields = ("date", "person", "text")
        return self.replace_readonly_alts_in_fields(request, fields, obj)

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None:
            fields.append("person")
            if not self.has_change_permission(request, obj):
                fields.append("text")
        return fields

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # Only set added_by during the first save.
            obj.author = request.user
        super().save_model(request, obj, form, change)

    @admin.display(description="")
    def author_search_icon(self, obj):
        if obj.author:
            qs = self.request.GET.copy()
            qs["author__id__exact"] = obj.author.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""
