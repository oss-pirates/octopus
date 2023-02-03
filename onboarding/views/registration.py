from django.urls import reverse_lazy
from django.views.generic import FormView
from django.views.generic.edit import CreateView

from people.models import Person

from ..forms import RegistrationForm, SkillsAndInterestsForm
from .mixins import AnonymousRequiredMixin, OnboardingSwitchRequiredMixin


class RegistrationView(
    OnboardingSwitchRequiredMixin, AnonymousRequiredMixin, CreateView
):
    template_name = "onboarding/registration.html"
    model = Person
    form_class = RegistrationForm
    success_url = reverse_lazy("onboarding:registration_next")


class RegistrationNextView(
    OnboardingSwitchRequiredMixin, AnonymousRequiredMixin, FormView
):
    template_name = "onboarding/registration_next.html"
    form_class = SkillsAndInterestsForm
    success_url = reverse_lazy("onboarding:registration_next")
