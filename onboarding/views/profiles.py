from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import TemplateView
from django.views.generic.edit import CreateView, UpdateView

from profiles.models import Profile

from ..forms import ProfileDeleteForm, ProfileForm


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
