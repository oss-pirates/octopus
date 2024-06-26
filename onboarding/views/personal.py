import io
import logging

import qrcode
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import FormView
from django.views.generic.edit import UpdateView
from qrplatba import QRPlatbaGenerator

from people.models import EmailChangeRequest, Person, PersonConsentLog
from shared.templatetags.shared_extras import gender_title

from ..forms import (
    ConsentsForm,
    ContactsForm,
    MembershipForm,
    PersonalDetailsForm,
    SkillsAndInterestsForm,
    SupporterForm,
)
from .mixins import ActiveMembershipApplicationMixin, ActiveSupporterApplicationMixin

logger = logging.getLogger()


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
        kwargs["has_pirate_email"] = self.object.pirate_email is not None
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


class ConsentsView(
    LoginRequiredMixin,
    ActiveMembershipApplicationMixin,
    ActiveSupporterApplicationMixin,
    UpdateView,
):
    template_name = "onboarding/consents.html"
    model = Person
    form_class = ConsentsForm
    success_url = reverse_lazy("onboarding:consents")

    def get_object(self):
        return self.request.user.person

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["hide_contact_by_koks"], kwargs["hide_contact_by_koks_help"] = (
            self.hide_contact_by_koks()
        )
        return kwargs

    def hide_contact_by_koks(self):
        person = self.get_object()
        if person.is_member_like:
            title = gender_title(person, "člen/ka", "člen", "členka")
            return True, f"Souhlas nelze odvolat, protože jste {title}."
        if person.is_supporter_like:
            title = gender_title(
                person,
                "registrovaný/á příznivec/kyně",
                "registrovaný příznivec",
                "registrovaná příznivkyně",
            )
            return True, f"Souhlas nelze odvolat, protože jste {title}."
        if self.active_membership_application:
            return (
                True,
                "Souhlas nelze odvolat, protože máte aktivní žádost stát se členem či členkou.",
            )
        if self.active_supporter_application:
            return (
                True,
                "Souhlas nelze odvolat, protože máte aktivní žádost stát se registrovaným příznivcem či příznivkyní.",
            )
        return False, None

    def form_valid(self, form):
        result = super().form_valid(form)
        messages.success(self.request, "Souhlasy byly uloženy.")
        person = self.request.user.person

        if "contact_by_koks" in form.changed_data:
            if form.cleaned_data["contact_by_koks"]:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.CONTACT_BY_KOKS,
                    action=PersonConsentLog.Action.GIVE,
                    person=person,
                )
            else:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.CONTACT_BY_KOKS,
                    action=PersonConsentLog.Action.REVOKE,
                    person=person,
                )

        if "contact_for_donations" in form.changed_data:
            if form.cleaned_data["contact_for_donations"]:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.CONTACT_FOR_DONATIONS,
                    action=PersonConsentLog.Action.GIVE,
                    person=person,
                )
            else:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.CONTACT_FOR_DONATIONS,
                    action=PersonConsentLog.Action.REVOKE,
                    person=person,
                )

        if "sms_voting" in form.changed_data:
            if form.cleaned_data["sms_voting"]:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_VOTING,
                    action=PersonConsentLog.Action.GIVE,
                    person=person,
                )
            else:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_VOTING,
                    action=PersonConsentLog.Action.REVOKE,
                    person=person,
                )

        if "sms_for_cf" in form.changed_data:
            if form.cleaned_data["sms_for_cf"]:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_FOR_CF,
                    action=PersonConsentLog.Action.GIVE,
                    person=person,
                )
            else:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_FOR_CF,
                    action=PersonConsentLog.Action.REVOKE,
                    person=person,
                )

        if "sms_info" in form.changed_data:
            if form.cleaned_data["sms_info"]:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_INFO,
                    action=PersonConsentLog.Action.GIVE,
                    person=person,
                )
            else:
                PersonConsentLog.objects.create(
                    consent=PersonConsentLog.Consent.SMS_INFO,
                    action=PersonConsentLog.Action.REVOKE,
                    person=person,
                )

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


@login_required
def payment_image_view(request):
    instructions = request.user.person.payment_instructions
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
