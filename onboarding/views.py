import io
import json
import logging
import re
from collections import defaultdict
from functools import cached_property

import qrcode
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpResponse, HttpResponseNotFound
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import FormView, TemplateView
from django.views.generic.edit import CreateView, UpdateView
from django_weasyprint import WeasyTemplateResponseMixin
from qrplatba import QRPlatbaGenerator

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from elections.models import Candidate
from organization.models import Team
from people.models import EmailChangeRequest, Person
from profiles.models import Profile
from sync.process import create_zulip_user
from sync.zulipapi import ZulipAPI

from .forms import (
    CandidateDeclarationForm,
    CandidateOccupationForm,
    ContactsForm,
    CreateZulipUserForm,
    HomeTeamForm,
    MembershipApplicationForm,
    MembershipForm,
    PersonalDetailsForm,
    ProfileDeleteForm,
    ProfileForm,
    RegistrationForm,
    SkillsAndInterestsForm,
    SupporterForm,
)

logger = logging.getLogger()


class ActiveMembershipApplicationMixin:
    @cached_property
    def active_membership_application(self):
        try:
            return MembershipApplication.objects.get(
                status__in=[
                    MembershipApplication.Status.NEW,
                    MembershipApplication.Status.INACTIVE,
                    MembershipApplication.Status.APPROVED,
                    MembershipApplication.Status.DONE,
                ],
                person=self.request.user.person,
            )
        except MembershipApplication.DoesNotExist:
            return None


class AnonymousRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("onboarding:home")
        return super().dispatch(request, *args, **kwargs)


class HomeView(TemplateView):
    template_name = "onboarding/home.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            if request.user.person is None:
                msg = "Došlo k nečekané chybě při vytváření uživatele. Pokud problémy přetrvají, obraťte se na podpora@pirati.cz"
                messages.warning(request, msg)
                logout(request)
        return super().dispatch(request, *args, **kwargs)


class RegistrationView(AnonymousRequiredMixin, CreateView):
    template_name = "onboarding/registration.html"
    model = Person
    form_class = RegistrationForm
    success_url = reverse_lazy("onboarding:registration_next")


class RegistrationNextView(AnonymousRequiredMixin, FormView):
    template_name = "onboarding/registration_next.html"
    form_class = SkillsAndInterestsForm
    success_url = reverse_lazy("onboarding:registration_next")


class ApplicationsView(
    LoginRequiredMixin, ActiveMembershipApplicationMixin, TemplateView
):
    template_name = "onboarding/applications.html"

    def get_active_supporter_application(self):
        try:
            return SupporterApplication.objects.get(
                status__in=[
                    SupporterApplication.Status.NEW,
                    SupporterApplication.Status.INACTIVE,
                    SupporterApplication.Status.APPROVED,
                ],
                person=self.request.user.person,
            )
        except SupporterApplication.DoesNotExist:
            return None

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
        context["supporter_application"] = self.get_active_supporter_application()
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

        if "supporter_apply" in request.POST:
            SupporterApplication.create(request.user.person, request.user)
            msg = "Žádost stát se registrovaným příznivcem byla vytvořena."
            messages.success(request, msg)

            if not request.user.person.is_verified:
                if VerificationApplication.get_active(request.user.person) is None:
                    self.create_verification_application(request)

        if "supporter_cancel" in request.POST:
            application = self.get_active_supporter_application()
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


class PersonalDetailsView(
    LoginRequiredMixin, ActiveMembershipApplicationMixin, UpdateView
):
    template_name = "onboarding/personal_details.html"
    model = Person
    form_class = PersonalDetailsForm
    success_url = reverse_lazy("onboarding:personal_details")

    def get_object(self):
        return self.request.user.person

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_verified"] = self.object.is_verified
        kwargs["is_member_like"] = self.object.is_member_like
        kwargs["is_supporter_like"] = self.object.is_supporter_like
        kwargs["is_candidate"] = self.object.is_candidate
        kwargs["has_membership_application"] = (
            self.active_membership_application is not None
        )
        return kwargs

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Osobní údaje byly uloženy.")

        if (
            form.cleaned_data["display_first_name"]
            == form.cleaned_data["official_first_name"]
            and form.cleaned_data["display_last_name"]
            == form.cleaned_data["official_last_name"]
        ):
            msg = "Zadali jste zobrazované jméno stejné jako úřední. Zvolte si zobrazované jméno jen pokud se liší od úředního."
            messages.warning(self.request, msg)

        if (
            "display_first_name" in form.changed_data
            or "display_last_name" in form.changed_data
        ):
            self.request.user.person.is_display_name_approved = False
            self.request.user.person.save()

        return result


class ContactsView(LoginRequiredMixin, ActiveMembershipApplicationMixin, UpdateView):
    template_name = "onboarding/contacts.html"
    model = Person
    form_class = ContactsForm
    success_url = reverse_lazy("onboarding:contacts")

    def get_object(self):
        return self.request.user.person

    def get_initial(self):
        initial = super().get_initial()
        initial["new_contact_email"] = self.request.user.person.contact_email
        return initial

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["is_member_like"] = self.object.is_member_like
        kwargs["is_candidate"] = self.object.is_candidate
        kwargs["has_membership_application"] = (
            self.active_membership_application is not None
        )
        return kwargs

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Kontakty byly uloženy.")
        person = self.request.user.person

        if "new_contact_email" in form.changed_data:
            if form.cleaned_data["new_contact_email"]:
                confirmation_url = settings.ONBOARDING_URL + reverse(
                    "onboarding:email_change_request_confirm",
                    kwargs={"token": "=tkn="},
                )
                confirmation_url = confirmation_url.replace("=tkn=", "{}")
                change = EmailChangeRequest.objects.create(
                    person=person,
                    target=EmailChangeRequest.Target.CONTACT_EMAIL,
                    new_email=form.cleaned_data["new_contact_email"],
                    confirmation_url=confirmation_url,
                )
                EmailChangeRequestResendView.send(self.request, change)
            else:
                for change in EmailChangeRequest.objects.filter(
                    person=person,
                    target=EmailChangeRequest.Target.CONTACT_EMAIL,
                    status=EmailChangeRequest.Status.NEW,
                ):
                    change.status = EmailChangeRequest.Status.CANCELLED
                    change.save()
                person.contact_email = None
                person.save()

        return result

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["contact_email_change_request"] = (
            EmailChangeRequest.objects.filter(
                person=self.request.user.person,
                target=EmailChangeRequest.Target.CONTACT_EMAIL,
                status=EmailChangeRequest.Status.NEW,
            )
            .order_by("-created_at")
            .first()
        )
        return context


class SkillsAndInterestsView(LoginRequiredMixin, FormView):
    template_name = "onboarding/skills_and_interests.html"
    form_class = SkillsAndInterestsForm
    success_url = reverse_lazy("onboarding:skills_and_interests")

    def get_initial(self):
        initial = super().get_initial()
        for tag in self.request.user.person.skill_tags.all():
            initial[SkillsAndInterestsForm.skill_field_name(tag)] = True
        for tag in self.request.user.person.interest_tags.all():
            initial[SkillsAndInterestsForm.interest_field_name(tag)] = True
        return initial

    def form_valid(self, form):
        result = super().form_valid(form)
        person = self.request.user.person
        person._history_user = self.request.user
        person.skill_tags.set(form.get_selected_skill_tags())
        person.interest_tags.set(form.get_selected_interest_tags())
        messages.success(self.request, "Dovednosti a zájmy byly uloženy.")
        return result


class EmailChangeRequestResendView(LoginRequiredMixin, View):
    @staticmethod
    def send(request, change):
        if change.target == EmailChangeRequest.Target.CONTACT_EMAIL:
            name = "kontaktní"
        elif change.target == EmailChangeRequest.Target.REGISTRATION_EMAIL:
            name = "registrační"

        try:
            change.send()
            msg = f"Email pro potvrzení nové {name} emailové adresy odeslán."
            messages.success(request, msg)
        except Exception:
            logger.error("Email change request send failed.", exc_info=True)
            msg = f"Nepodařilo se odeslat email pro potvrzení nové {name} emailové adresy. Odešleme ho jakmile to bude možné."
            messages.warning(request, msg)

    def get(self, request, *args, **kwargs):
        change = (
            EmailChangeRequest.objects.filter(
                id=kwargs["pk"],
                person=request.user.person,
                status=EmailChangeRequest.Status.NEW,
            )
            .order_by("-created_at")
            .first()
        )
        if change:
            self.send(request, change)

        return redirect("onboarding:contacts")


class EmailChangeRequestConfirmView(View):
    def get(self, request, token, *args, **kwargs):
        change = EmailChangeRequest.objects.filter(token=token).first()

        success = False
        if change:
            if change.status == EmailChangeRequest.Status.NEW:
                change.process()
                success = True
            elif change.status == EmailChangeRequest.Status.DONE:
                success = True

        if success:
            if change.target == EmailChangeRequest.Target.CONTACT_EMAIL:
                msg = "Kontaktní emailová adresa byla potvrzena."
                messages.success(request, msg)
            elif change.target == EmailChangeRequest.Target.REGISTRATION_EMAIL:
                msg = "Registrační emailová adresa byla potvrzena."
                messages.success(request, msg)
        else:
            messages.warning(request, "Neplatný požadavek.")

        return redirect("onboarding:contacts")


class ProfilesView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/profiles.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        political_profile = (
            self.request.user.person.profile_set.live()
            .filter(kind=Profile.Kind.POLITICAL)
            .first()
        )
        pirate_profile = (
            self.request.user.person.profile_set.live()
            .filter(kind=Profile.Kind.PIRATE)
            .first()
        )
        old_profiles = self.request.user.person.profile_set.live().exclude(
            kind__in=[Profile.Kind.POLITICAL, Profile.Kind.PIRATE]
        )
        context["political_profile"] = political_profile
        context["pirate_profile"] = pirate_profile
        context["old_profiles"] = old_profiles
        return context


class ProfileCreateView(LoginRequiredMixin, CreateView):
    template_name = "onboarding/profile_create.html"
    model = Profile
    form_class = ProfileForm

    def get(self, request, *args, **kwargs):
        kind = self.kwargs.get("kind")
        if kind not in [Profile.Kind.POLITICAL, Profile.Kind.PIRATE]:
            return redirect("onboarding:profiles")
        if self.request.user.person.profile_set.live().filter(kind=kind).exists():
            return redirect(reverse("onboarding:profile_update", args=(kind,)))
        return super().get(request, *args, **kwargs)

    def get_success_url(self):
        return reverse("onboarding:profile_update", args=(self.object.kind,))

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["kind_display"] = next(
            k.label for k in Profile.Kind if k.value == self.kwargs.get("kind")
        )
        return context

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["initial_kind"] = self.kwargs.get("kind")
        return kwargs

    def form_valid(self, form):
        form.instance.person = self.request.user.person
        result = super().form_valid(form)
        messages.success(self.request, "Medailonek byl vytvořen.")
        return result

    def form_invalid(self, form):
        result = super().form_invalid(form)
        msg = "Nelze vytvořit. Opravte prosím chybné údaje níže."
        messages.warning(self.request, msg)
        return result


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "onboarding/profile_update.html"
    model = Profile
    form_class = ProfileForm

    def get(self, request, *args, **kwargs):
        kind = self.kwargs.get("kind")
        if kind not in [Profile.Kind.POLITICAL, Profile.Kind.PIRATE]:
            return redirect("onboarding:profiles")
        if not self.request.user.person.profile_set.live().filter(kind=kind).exists():
            return redirect(reverse("onboarding:profile_create", args=(kind,)))
        return super().get(request, *args, **kwargs)

    def get_object(self, queryset=None):
        return self.request.user.person.profile_set.live().get(
            kind=self.kwargs.get("kind")
        )

    def get_success_url(self):
        return reverse("onboarding:profile_update", args=(self.object.kind,))

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Medailonek byl uložen.")
        return result

    def form_invalid(self, form):
        result = super().form_invalid(form)
        msg = "Nelze uložit. Opravte prosím chybné údaje níže."
        messages.warning(self.request, msg)
        return result


class ProfileDeleteView(LoginRequiredMixin, UpdateView):
    template_name = "onboarding/profile_delete.html"
    model = Profile
    form_class = ProfileDeleteForm
    success_url = reverse_lazy("onboarding:profiles")

    def get_object(self, queryset=None):
        return self.request.user.person.profile_set.live().get(
            kind=self.kwargs.get("kind")
        )

    def form_valid(self, form):
        result = super().form_valid(form)
        profile = self.get_object()
        profile.soft_delete()
        messages.success(self.request, "Medailonek byl smazán.")
        return result


class ProfileTransferView(LoginRequiredMixin, View):
    def get(self, request, kind, new_kind, *args, **kwargs):
        if kind not in [
            Profile.Kind.PARLIMENTARY,
            Profile.Kind.PERSONAL,
            Profile.Kind.REPRESENTATIVE,
        ]:
            return redirect("onboarding:profiles")
        if new_kind not in [Profile.Kind.POLITICAL, Profile.Kind.PIRATE]:
            return redirect("onboarding:profiles")
        if self.request.user.person.profile_set.live().filter(kind=new_kind).exists():
            return redirect("onboarding:profiles")

        profile = self.request.user.person.profile_set.live().filter(kind=kind).first()
        if profile:
            profile.kind = new_kind
            profile.save()

        return redirect("onboarding:profiles")


class MembershipView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    template_name = "onboarding/membership.html"
    model = Person
    form_class = MembershipForm
    success_url = reverse_lazy("onboarding:membership")

    def test_func(self):
        return self.request.user.person.is_member_like

    def get_object(self):
        return self.request.user.person

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Nastavení byla uložena.")
        return result


class SupporterView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
    template_name = "onboarding/supporter.html"
    model = Person
    form_class = SupporterForm
    success_url = reverse_lazy("onboarding:supporter")

    def test_func(self):
        return self.request.user.person.is_supporter_like

    def get_object(self):
        return self.request.user.person

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Nastavení byla uložena.")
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


class SystemsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/systems.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.person.zulip_id is None:
            context["has_zulip"] = False
            context["create_zulip_user_form"] = CreateZulipUserForm()
        else:
            context["has_zulip"] = True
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


class ElectionsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/elections.html"

    def get(self, request, *args, **kwargs):
        if not self.request.user.person.is_candidate:
            messages.warning(
                request,
                "Nejste na kandidátní listině. Pokud si myslíte, že je to chyba, kontaktujte oblastní předsednictvo či koordinátora.",
            )
            return redirect("onboarding:home")
        return super().get(request, *args, **kwargs)

    @staticmethod
    def get_actual_candidates(person):
        return person.candidate_set.filter(
            candidates_list__election__is_actual=True
        ).select_related("candidates_list", "candidates_list__election")

    @staticmethod
    def make_form_prefix(kind, candidate):
        return f"{kind}-candidate-{candidate.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        actual_candidates = self.get_actual_candidates(self.request.user.person)
        for candidate in actual_candidates:
            candidate.declaration_form = CandidateDeclarationForm(
                instance=candidate, prefix=self.make_form_prefix("D", candidate)
            )
            candidate.occupation_form = CandidateOccupationForm(
                instance=candidate, prefix=self.make_form_prefix("O", candidate)
            )

        past_candidates = self.request.user.person.candidate_set.filter(
            candidates_list__election__is_actual=False
        ).select_related("candidates_list", "candidates_list__election")

        context["actual_candidates"] = actual_candidates
        context["past_candidates"] = past_candidates
        return context

    def post(self, request, *args, **kwargs):
        actual_candidates = self.get_actual_candidates(request.user.person)
        for candidate in actual_candidates:
            form = CandidateDeclarationForm(
                request.POST,
                request.FILES,
                instance=candidate,
                prefix=self.make_form_prefix("D", candidate),
            )
            if form.is_valid():
                if form.has_changed():
                    if candidate.is_declaration_file_ok:
                        messages.warning(request, "Již máme potvrzený scan prohlášení.")
                    else:
                        form.save()
                        messages.success(request, "Scan prohlášení byl uložen.")

            form = CandidateOccupationForm(
                request.POST,
                instance=candidate,
                prefix=self.make_form_prefix("O", candidate),
            )
            if form.is_valid():
                if form.has_changed():
                    form.save()
                    messages.success(request, "Povolání bylo uloženo.")

        return redirect("onboarding:elections")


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


@login_required
def payment_image_view(request):
    instructions = request.user.person.payment_instructions()
    generator = QRPlatbaGenerator(
        settings.PAYMENTS_ACCOUNT_NUMBER,
        x_vs=instructions["variable_symbol"],
        x_ss=instructions["specific_symbol"],
        message=instructions["note"],
    )
    img = qrcode.make(generator.get_text(), border=3, box_size=3)
    buffer = io.BytesIO()
    img.save(buffer, "png")
    return HttpResponse(buffer.getvalue(), content_type="image/png")
