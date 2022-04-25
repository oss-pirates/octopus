from operator import itemgetter

from django.contrib import messages
from django.contrib.auth.models import Group as AuthGroup
from django.shortcuts import redirect
from django.views import View
from django.views.generic import TemplateView

from people.models import Person
from sync.ldapdb import LdapDB


class UserAuthGroupChangeView(View):
    def get(self, request, id, *args, **kwargs):
        response = redirect(request.META.get("HTTP_REFERER") or "admin:index")

        try:
            group = request.user.available_groups.get(id=id)
        except AuthGroup.DoesNotExist:
            messages.error(request, "Neplatná skupina oprávnění.")
            return response

        request.user.set_active_group(group)
        messages.success(request, f"Aktivní oprávnění byla změněna na: {group}")
        return response


class HelpView(TemplateView):
    template_name = "admin/help.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["status_marks_info"] = Person.status_marks_info()
        return context


class LDAPGroupsView(TemplateView):
    template_name = "admin/ldap_groups.html"

    def get_groups_from_ldap(self):
        ldapdb = LdapDB()
        ldap_groups = ldapdb.find_groups_with_forum_id()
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
