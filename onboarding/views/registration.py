from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import FormView
from django.views.generic.edit import CreateView

from people.models import Person
from shared.sanitizers import extract_text
from sync.connections import keycloak_api

from ..forms import RegistrationForm, SkillsAndInterestsForm
from ..models import Registration
from .mixins import AnonymousRequiredMixin


class RegistrationView(AnonymousRequiredMixin, CreateView):
    template_name = "onboarding/registration.html"
    model = Person
    form_class = RegistrationForm
    success_url = reverse_lazy("onboarding:registration")

    def form_valid(self, form):
        super().form_valid(form)
        person = self.object
        referer = extract_text(self.request.GET.get("r", "")) or None

        registration = Registration.objects.create(
            person=person,
            subscribe_newsletter=form.cleaned_data["subscribe_newsletter"],
            referer=referer,
        )
        registration.send_confirmation_email()

        keycloak_id = keycloak_api.create_user(
            person.id,
            person.username,
            person.registration_email,
            person.first_name,
            person.last_name,
            form.cleaned_data["password"],
        )

        person.keycloak_id = keycloak_id
        person.save()

        return redirect(
            "onboarding:registration_next", token=registration.next_step_token
        )

    def form_invalid(self, form):
        messages.error(self.request, "Opravte prosím chybné údaje níže.")
        return super().form_invalid(form)


class RegistrationNextView(AnonymousRequiredMixin, FormView):
    template_name = "onboarding/registration_next.html"
    form_class = SkillsAndInterestsForm

    def get_success_url(self):
        return reverse(
            "onboarding:registration_next", kwargs={"token": self.kwargs.get("token")}
        )

    def get_registration(self):
        """Returns tuple (registration, is_confirmation)"""
        token = self.kwargs.get("token")

        try:
            registration = Registration.objects.select_related("person").get(
                next_step_token=token
            )
            return registration, False
        except Registration.DoesNotExist:
            pass

        try:
            registration = Registration.objects.select_related("person").get(
                confirmation_token=token
            )
            return registration, True
        except Registration.DoesNotExist:
            pass

        return None, None

    def get(self, request, *args, **kwargs):
        registration, is_confirmation = self.get_registration()

        if not registration:
            messages.warning(self.request, "Chybný registrační odkaz.")
            return redirect("onboarding:home")

        if is_confirmation and not registration.is_finished:
            registration.finish("potvrzena odkazem z registračního emailu")

        self.registration = registration
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["registration"] = self.registration
        return context

    def form_valid(self, form):
        result = super().form_valid(form)
        registration, _ = self.get_registration()

        if not registration:
            messages.warning(self.request, "Chybný registrační odkaz.")
            return redirect("onboarding:home")

        registration.is_next_step_finished = True
        registration.save()

        person = registration.person
        person.skill_tags.set(form.get_selected_skill_tags())
        person.interest_tags.set(form.get_selected_interest_tags())

        messages.success(self.request, "Dovednosti a zájmy byly uloženy.")
        return result
