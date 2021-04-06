import json
import logging
from collections import defaultdict

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import TemplateView

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from organization.models import Team

from .forms import RegionDistrictForm

logger = logging.getLogger()


class HomeView(TemplateView):
    template_name = "onboarding/home.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("onboarding:applications")
        return super().dispatch(request, *args, **kwargs)


class ApplicationsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/applications.html"

    def get_active_verification_application(self):
        try:
            return VerificationApplication.objects.get(
                status=VerificationApplication.NEW, person=self.request.user.person
            )
        except VerificationApplication.DoesNotExist:
            return None

    def get_active_supporter_application(self):
        try:
            return SupporterApplication.objects.get(
                status=SupporterApplication.NEW, person=self.request.user.person
            )
        except SupporterApplication.DoesNotExist:
            return None

    def get_active_membership_application(self):
        try:
            return MembershipApplication.objects.get(
                status=MembershipApplication.NEW, person=self.request.user.person
            )
        except MembershipApplication.DoesNotExist:
            return None

    def get_districts(self):
        districts = defaultdict(list)
        for district in Team.objects.filter(type=Team.MS, is_terminated=False):
            districts[district.parent_id].append(
                {"id": district.id, "name": district.name}
            )
        return districts

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        districts = self.get_districts()

        district_initial_option = (None, "--- vyberte místní sdružení ---")
        district_none_option = (
            RegionDistrictForm.NO_DISTRICT,
            "nebydlím v oblasti kde působí místní sdružení",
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

            context["region_district_form"] = RegionDistrictForm(
                initial={
                    "region": person.region.id,
                    "district": person.district.id
                    if person.district
                    else RegionDistrictForm.NO_DISTRICT,
                },
                district_choices=district_choices,
            )
        else:
            context["region_district_form"] = RegionDistrictForm()

        context["verification_application"] = self.get_active_verification_application()
        context["supporter_application"] = self.get_active_supporter_application()
        context["membership_application"] = self.get_active_membership_application()

        return context

    def post(self, request, *args, **kwargs):
        if "change_region_district" in request.POST:
            form = RegionDistrictForm(request.POST)
            if form.is_valid():
                region = form.cleaned_data.get("region")
                district_id = form.cleaned_data.get("district")
                if district_id == RegionDistrictForm.NO_DISTRICT:
                    district = None
                else:
                    try:
                        district = Team.objects.get(
                            id=district_id,
                            parent=region,
                            type=Team.MS,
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
                    person.region = region
                    person.district = district
                    person._change_reason = "Změna oblastního sdružení v nalodění."
                    person.save()

                messages.success(request, "Oblastní sdružení bylo nastaveno.")

        if "verification_apply" in request.POST:
            self.create_verification_application(request)

        if "verification_cancel" in request.POST:
            application = self.get_active_verification_application()
            if application is not None:
                application.cancel(request.user)
                messages.success(request, "Žádost o ověření identity byla zrušena.")

        if "supporter_apply" in request.POST:
            team = request.user.person.district or request.user.person.region
            SupporterApplication.create(request.user.person, team, request.user)
            messages.success(
                request, "Žádost stát se registrovaným příznivcem byla vytvořena."
            )

            if not request.user.person.is_verified:
                if self.get_active_verification_application() is None:
                    self.create_verification_application(request)

        if "supporter_cancel" in request.POST:
            application = self.get_active_supporter_application()
            if application is not None:
                application.cancel(request.user)
                messages.success(
                    request, "Žádost stát se registrovaným příznivcem byla zrušena."
                )

        if "membership_apply" in request.POST:
            team = request.user.person.district or request.user.person.region
            MembershipApplication.create(request.user.person, team, request.user)
            messages.success(request, "Žádost stát se členem byla vytvořena.")

            if not request.user.person.is_verified:
                if self.get_active_verification_application() is None:
                    self.create_verification_application(request)

        if "membership_cancel" in request.POST:
            application = self.get_active_membership_application()
            if application is not None:
                application.cancel(request.user)
                messages.success(request, "Žádost stát se členem byla zrušena.")

        return redirect("onboarding:applications")

    def create_verification_application(self, request):
        VerificationApplication.create(request.user.person, request.user)
        messages.success(request, "Žádost o ověření identity byla vytvořena.")
