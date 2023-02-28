import hashlib
import logging
import re
from datetime import date

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import redirect
from django.views.generic import TemplateView

from elections.models import Candidate
from sync.process import create_zulip_user
from sync.zulipapi import ZulipAPI

from ..forms import CreateZulipUserForm

logger = logging.getLogger()


class HomeView(TemplateView):
    template_name = "onboarding/home.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            if request.user.person is None:
                msg = "Došlo k nečekané chybě při vytváření uživatele. Pokud problémy přetrvají, obraťte se na podpora@pirati.cz"
                messages.warning(request, msg)
                logout(request)
        return super().dispatch(request, *args, **kwargs)


class SystemsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/systems.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.request.user.person.zulip_id is None:
            context["has_zulip"] = False
            context["create_zulip_user_form"] = CreateZulipUserForm()
        else:
            context["has_zulip"] = True

        # HACK: temporary (lol!) setup for CF mail alias
        if self.request.user.person.group_memberships.filter(
            group__shortcut="pir_cen_mailer"
        ).exists():
            date_num = int(date.today().strftime("%Y%m%d"))
            hash = hashlib.md5(str(6421212 * date_num - 1).encode("utf-8"))
            magic = hash.hexdigest()[:8]
            context["cf_mail_alias"] = f"cf-{magic}@pirati.cz"
        else:
            context["cf_mail_alias"] = None

        return context

    def post(self, request, *args, **kwargs):
        if "create_zulip_user" in request.POST:
            form = CreateZulipUserForm(request.POST)
            if form.is_valid():
                if request.user.person.zulip_id is None:
                    zapi = ZulipAPI()
                    zulip_id = create_zulip_user(zapi, request.user.person)
                    if zulip_id:
                        messages.success(request, "Účet v Zulipu byl vytvořen.")
                    else:
                        messages.warning(
                            request, "Vytvoření účtu v Zulipu se nezdařilo."
                        )

        if "generate_smtp_password" in request.POST:
            password = request.user.person.reset_smtp_password()
            context = self.get_context_data(**kwargs)
            context["smtp_password"] = password
            return self.render_to_response(context)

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
