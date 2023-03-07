import json
import logging
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import TemplateView
from django.views.generic.edit import UpdateView
from django_weasyprint import WeasyTemplateResponseMixin

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from organization.models import Team
from people.models import Person

from ..forms import HomeTeamForm, MembershipApplicationForm, SupporterApplicationForm
from .mixins import ActiveMembershipApplicationMixin, ActiveSupporterApplicationMixin

logger = logging.getLogger()


class ApplicationsView(
    LoginRequiredMixin,
    ActiveMembershipApplicationMixin,
    ActiveSupporterApplicationMixin,
    TemplateView,
):
    template_name = "onboarding/applications.html"

    def get_districts(self):
        districts = defaultdict(list)
        for district in Team.objects.live().filter(type=Team.Type.MS):
            districts[district.region_id].append(
                {"id": district.id, "name": district.name}
            )
        return districts

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        districts = self.get_districts()

        district_initial_option = (None, "--- vyberte místní sdružení ---")
        district_none_option = (
            HomeTeamForm.NO_DISTRICT,
            "nechci si zvolit místní sdružení",
        )

        context["js_districts"] = json.dumps(districts)
        context["js_district_initial_option"] = json.dumps(district_initial_option)
        context["js_district_none_option"] = json.dumps(district_none_option)

        person = self.request.user.person
        if person.region:
            district_choices = [district_initial_option]
            district_choices += [
                (d["id"], d["name"]) for d in districts[person.region.id]
            ]
            district_choices.append(district_none_option)

            context["home_team_form"] = HomeTeamForm(
                initial={
                    "region": person.region.id,
                    "district": person.district.id
                    if person.district
                    else HomeTeamForm.NO_DISTRICT,
                },
                district_choices=district_choices,
            )
        else:
            context["home_team_form"] = HomeTeamForm()

        context["verification_application"] = VerificationApplication.get_active(person)
        context["supporter_application"] = self.active_supporter_application
        context["membership_application"] = self.active_membership_application

        return context

    def post(self, request, *args, **kwargs):
        if "change_home_team" in request.POST:
            if not request.user.person.can_change_home_team:
                messages.error(request, "Nemůžete si změnit oblastní sdružení.")
                return redirect("onboarding:applications")

            form = HomeTeamForm(request.POST)
            if form.is_valid():
                region = form.cleaned_data.get("region")
                district_id = form.cleaned_data.get("district")
                if district_id == HomeTeamForm.NO_DISTRICT:
                    district = None
                else:
                    try:
                        district = Team.objects.get(
                            id=district_id,
                            region=region,
                            type=Team.Type.MS,
                            is_terminated=False,
                        )
                    except Team.DoesNotExist:
                        logger.warning(
                            "Wrong district in region district change form: region_id=%s district_id=%s",
                            region.id,
                            district_id,
                        )
                        messages.error(request, "Chyba při výběru místního sdružení.")
                        return redirect("onboarding:applications")

                person = request.user.person
                if person.region != region or person.district != district:
                    person.home_team = district or region
                    person._change_reason = "Změna oblastního sdružení v nalodění."
                    person.save()

                messages.success(request, "Oblastní sdružení bylo nastaveno.")

        if "verification_apply" in request.POST:
            self.create_verification_application(request)

        if "verification_cancel" in request.POST:
            application = VerificationApplication.get_active(request.user.person)
            if application is not None and application.status in [
                VerificationApplication.Status.NEW,
                VerificationApplication.Status.INACTIVE,
            ]:
                application.cancel(request.user)
                messages.success(request, "Žádost ověření totožnosti byla zrušena.")

        if "supporter_cancel" in request.POST:
            application = self.active_supporter_application
            if application is not None and application.status in [
                SupporterApplication.Status.NEW,
                SupporterApplication.Status.INACTIVE,
            ]:
                application.cancel(request.user)
                msg = "Žádost stát se registrovaným příznivcem byla zrušena."
                messages.success(request, msg)

        if "membership_cancel" in request.POST:
            application = self.active_membership_application
            if application is not None and application.status in [
                MembershipApplication.Status.NEW,
                MembershipApplication.Status.INACTIVE,
            ]:
                application.cancel(request.user)
                messages.success(request, "Žádost stát se členem byla zrušena.")

        return redirect("onboarding:applications")

    def create_verification_application(self, request):
        VerificationApplication.create(request.user.person, request.user)
        messages.success(request, "Žádost ověření totožnosti byla vytvořena.")


class SupporterApplicationView(
    LoginRequiredMixin, ActiveSupporterApplicationMixin, UpdateView
):
    template_name = "onboarding/supporter_application.html"
    model = Person
    form_class = SupporterApplicationForm
    success_url = reverse_lazy("onboarding:applications")

    def get(self, request, *args, **kwargs):
        if (
            not self.request.user.person.can_apply_for_supporter
            or self.active_supporter_application
        ):
            return redirect("onboarding:applications")
        return super().get(request, *args, **kwargs)

    def get_object(self):
        return self.request.user.person

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_verified"] = self.object.is_verified
        return kwargs

    def form_valid(self, form):
        result = super().form_valid(form)
        SupporterApplication.create(self.request.user.person, self.request.user)
        messages.success(self.request, "Žádost registrace příznivce byla vytvořena.")

        if not self.request.user.person.is_verified:
            if VerificationApplication.get_active(self.request.user.person) is None:
                VerificationApplication.create(
                    self.request.user.person, self.request.user
                )
                msg = "Žádost ověření totožnosti byla vytvořena."
                messages.success(self.request, msg)

        return result


class MembershipApplicationView(
    LoginRequiredMixin, ActiveMembershipApplicationMixin, UpdateView
):
    template_name = "onboarding/membership_application.html"
    model = Person
    form_class = MembershipApplicationForm
    success_url = reverse_lazy("onboarding:applications")

    def get(self, request, *args, **kwargs):
        if (
            not self.request.user.person.can_apply_for_membership
            or self.active_membership_application
        ):
            return redirect("onboarding:applications")
        return super().get(request, *args, **kwargs)

    def get_object(self):
        return self.request.user.person

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_verified"] = self.object.is_verified
        return kwargs

    def form_valid(self, form):
        result = super().form_valid(form)
        MembershipApplication.create(self.request.user.person, self.request.user)
        messages.success(self.request, "Žádost stát se členem byla vytvořena.")

        if not self.request.user.person.is_verified:
            if VerificationApplication.get_active(self.request.user.person) is None:
                VerificationApplication.create(
                    self.request.user.person, self.request.user
                )
                msg = "Žádost ověření totožnosti byla vytvořena."
                messages.success(self.request, msg)

        return result


class MembershipApplicationPdfView(
    LoginRequiredMixin,
    WeasyTemplateResponseMixin,
    ActiveMembershipApplicationMixin,
    TemplateView,
):
    template_name = "applications/membership_application_pdf.html"

    def get(self, request, *args, **kwargs):
        if self.active_membership_application is None:
            return redirect("onboarding:applications")
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["person"] = self.request.user.person
        context["application"] = self.active_membership_application
        return context

    def get_pdf_filename(self):
        return f"prihlaska_pirati_{self.active_membership_application.id}.pdf"
