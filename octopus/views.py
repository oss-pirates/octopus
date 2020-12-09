from django.views.generic import TemplateView


class UserGroupsChangeView(TemplateView):
    template_name = "admin/user_groups_change.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        return context
