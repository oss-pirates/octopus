from django.contrib import messages
from django.urls import reverse
from django.views.generic import FormView

from users.forms import GroupsChangeForm


class UserGroupsChangeView(FormView):
    template_name = "admin/user_groups_change.html"
    form_class = GroupsChangeForm

    def get_success_url(self):
        return reverse("admin:index")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        return context

    def get_initial(self):
        initial = super().get_initial()
        initial["group"] = self.request.user.get_active_group()
        return initial

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def form_valid(self, form):
        group = form.cleaned_data["group"]
        self.request.user.groups.set([group])
        messages.success(self.request, f"Aktivní oprávnění byla změněna na: {group}")
        return super().form_valid(form)
