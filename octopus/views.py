from operator import itemgetter

from django.contrib import messages
from django.contrib.auth.models import Group as AuthGroup
from django.shortcuts import redirect
from django.views import View
from django.views.generic import TemplateView

from people.models import Person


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
        context["title"] = "Nápověda"
        context["status_marks_info"] = Person.status_marks_info()
        return context
