from urllib.parse import quote

from django.contrib import admin
from django.contrib.contenttypes.admin import GenericStackedInline, GenericTabularInline
from django.urls import reverse
from django.utils.html import format_html

from .forms import CommentForm, DatedNoteForm
from .models import Comment, DatedNote


class CommentInline(GenericTabularInline):
    model = Comment
    fields = ["text_html", "author_info", "created_at", "change_link"]
    readonly_fields = ["text_html", "author_info", "created_at", "change_link"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        # save request for creating change_link
        self.request = request
        return (
            super()
            .get_queryset(request)
            .select_related("author")
            .order_by("created_at")
        )

    @admin.display(description="")
    def change_link(self, obj=None):
        if obj and obj.can_change(self.request.user):
            url = reverse("admin:comments_comment_change", args=(obj.id,))
            return format_html(
                '<a href="{}?next={}">✎</a>', url, quote(self.request.path)
            )
        return ""


class CommentAddInline(GenericStackedInline):
    model = Comment
    form = CommentForm
    extra = 0
    show_change_link = True
    fields = ["text"]
    verbose_name = "komentář"
    verbose_name_plural = "nový komentář"

    def has_add_permission(self, request, obj=None):
        if not obj:
            return False
        gconfig = request.user.get_active_group_config()
        return "comments" in gconfig.get_editable_fields(obj.__class__)

    def has_view_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class DatedNoteInline(admin.TabularInline):
    # WARNING: there is also `headerless_dated_note_inline.html` for tabs!
    template = "admin/dated_note_inline.html"
    model = DatedNote
    fields = ["date", "text_html", "author_info", "change_link"]
    readonly_fields = ["date", "text_html", "author_info", "change_link"]

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        # save request for creating change_link
        self.request = request
        return super().get_queryset(request).select_related("author").order_by("date")

    @admin.display(description="")
    def change_link(self, obj=None):
        if obj and obj.can_change(self.request.user):
            url = reverse("admin:comments_datednote_change", args=(obj.id,))
            return format_html(
                '<a href="{}?next={}">✎</a>', url, quote(self.request.path)
            )
        return ""


class DatedNoteAddInline(admin.StackedInline):
    model = DatedNote
    form = DatedNoteForm
    extra = 0
    show_change_link = True
    fields = ["date", "text"]
    verbose_name = "datovaná poznámka"
    verbose_name_plural = "nová datovaná poznámka"

    def has_add_permission(self, request, obj=None):
        if not obj:
            return False
        gconfig = request.user.get_active_group_config()
        return "dated_note" in gconfig.get_editable_fields(obj.__class__)

    def has_view_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
