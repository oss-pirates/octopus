from .inlines import CommentAddInline, CommentInline
from .models import Comment


class CommentsAdminMixin:
    """
    Mixin for ModelAdmin
    """

    def get_inlines(self, request, obj):
        inlines = super().get_inlines(request, obj) or []
        if obj:
            return inlines + [CommentInline, CommentAddInline]
        return inlines

    def save_formset(self, request, form, formset, change):
        if formset.model == Comment:
            instances = formset.save(commit=False)
            for instance in instances:
                if instance._state.adding:
                    instance.author = request.user
                    instance.save()
            formset.save_m2m()
        else:
            super().save_formset(request, form, formset, change)
