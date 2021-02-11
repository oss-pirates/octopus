from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin

from applications.models import SupporterApplication, Verification
from octopus.utils import running_in_test_env
from organization.models import Team

from .models import Person


class PersonActionsView(SingleObjectMixin, TemplateView):
    template_name = "admin/person_actions.html"
    model = Person

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["person"] = self.object
        context["running_in_test_env"] = running_in_test_env()

        if running_in_test_env():
            if self.object.status == Person.PERSON:
                context["supporter_application_available"] = True
                context["teams"] = Team.objects.filter(type__in=[Team.KS, Team.MS])

        return context

    def post(self, request, *args, **kwargs):
        person = self.get_object()

        if "_create_verification" in request.POST:
            Verification.create(person, request.user, "vytvořena v Chobotnici")
            messages.success(
                request, f"Žádost o ověření osoby {person} byla vytvořena."
            )
            return redirect("admin:applications_verification_changelist")

        if "_create_supporter_application" in request.POST:
            team = Team.objects.get(id=int(request.POST.get("supporter_team_id")))
            SupporterApplication.create(
                person, team, request.user, "vytvořena v Chobotnici"
            )
            messages.success(
                request, f"Žádost stát se RegP osoby {person} byla vytvořena."
            )
            return redirect("admin:applications_supporterapplication_changelist")

        raise NotImplementedError()
