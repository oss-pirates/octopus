import logging
import re

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import redirect
from django.views.generic import TemplateView

from elections.models import Candidate
from organization.models import TeamMembership
from sync.connections import zulip_api
from sync.process import create_zulip_user

from ..forms import CreateZulipUserForm

logger = logging.getLogger()


class HomeView(TemplateView):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            if request.user.person is None:
                msg = "Došlo k nečekané chybě při vytváření uživatele. Pokud problémy přetrvají, obraťte se na podpora@pirati.cz"
                messages.warning(request, msg)
                logout(request)
        return super().dispatch(request, *args, **kwargs)

    def get_template_names(self):
        if self.request.user.is_authenticated:
            return ["onboarding/home_user.html"]
        return ["onboarding/home.html"]


class SystemsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/systems.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        person = self.request.user.person

        context["show_zulip_form"] = False
        if person.zulip_id is None:
            if (
                person.is_member_like
                or person.is_supporter_like
                or person.teammembership_set.active().filter(
                    role=TeamMembership.Role.CONTRACTOR
                )
            ):
                context["show_zulip_form"] = True
                context["has_zulip"] = False
                context["create_zulip_user_form"] = CreateZulipUserForm()
        else:
            context["show_zulip_form"] = True
            context["has_zulip"] = True

        if person.pirate_email and person.get_pirate_email_account().has_smtp:
            context["can_use_smtp"] = True
        else:
            context["can_use_smtp"] = False

        context["smtp_password"] = self.request.session.pop("smtp_password", None)

        return context

    def post(self, request, *args, **kwargs):
        if "create_zulip_user" in request.POST:
            form = CreateZulipUserForm(request.POST)
            if form.is_valid():
                if request.user.person.zulip_id is None:
                    zulip_id = create_zulip_user(zulip_api, request.user.person)
                    if zulip_id:
                        messages.success(request, "Účet v Zulipu byl vytvořen.")
                    else:
                        messages.warning(
                            request, "Vytvoření účtu v Zulipu se nezdařilo."
                        )

        if "generate_smtp_password" in request.POST:
            email_account = request.user.person.get_pirate_email_account()
            password = email_account.reset_password()
            request.session["smtp_password"] = password
            return redirect("onboarding:systems")

        return redirect("onboarding:systems")


@login_required
def protected_media_view(request):
    file_path = request.path.replace("/protected-media/", "")

    try:
        candidate = Candidate.objects.get(declaration_file=file_path)
    except Candidate.DoesNotExist:
        return HttpResponseNotFound()

    if candidate.person != request.user.person:
        return HttpResponseNotFound()

    response = HttpResponse(status=200)
    response["Content-Type"] = ""
    response["X-Accel-Redirect"] = re.sub(
        "/protected-media/", "/media-protected/", request.path
    )
    return response
