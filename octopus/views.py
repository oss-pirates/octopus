from operator import itemgetter

from django.contrib import messages
from django.urls import reverse
from django.views.generic import FormView, TemplateView

from users.forms import GroupsChangeForm

from . import ldapdb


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


class HelpView(TemplateView):
    template_name = "admin/help.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        return context


class LDAPGroupsView(TemplateView):
    template_name = "admin/ldap_groups.html"

    def get_groups_from_ldap(self):
        conn = ldapdb.get_ldap_conn()
        ldap_groups = ldapdb.find_groups_with_forum_id(conn)
        groups = []
        for group in ldap_groups:
            groups.append(
                {
                    "cn": ldapdb.get_cn(group),
                    "forum_id": ldapdb.get_forum_id(group),
                    "description": ldapdb.get_description(group),
                }
            )
        return sorted(groups, key=itemgetter("description"))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["groups"] = self.get_groups_from_ldap()
        return context
