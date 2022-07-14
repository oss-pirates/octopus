from urllib.parse import quote

from django.contrib import admin
from django.contrib.contenttypes.admin import GenericStackedInline, GenericTabularInline
from django.urls import reverse
from django.utils.html import format_html

from .forms import CommentForm
from .models import Comment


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
    verbose_name = "nový komentář"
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
