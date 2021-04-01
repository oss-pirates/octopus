from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import TemplateView

from applications.models import Verification

from .forms import VerificationAppliactionForm


class HomeView(TemplateView):
    template_name = "onboarding/home.html"

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("onboarding:applications")
        return super().dispatch(request, *args, **kwargs)


class ApplicationsView(LoginRequiredMixin, TemplateView):
    template_name = "onboarding/applications.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["verification_form"] = VerificationAppliactionForm()

        try:
            context["verification_application"] = Verification.objects.get(
                status=Verification.NEW, person=self.request.user.person
            )
        except Verification.DoesNotExist:
            context["verification_application"] = None

        return context

    def post(self, request, *args, **kwargs):
        if "verification" in request.POST:
            Verification.create(request.user.person, request.user)
        return redirect("onboarding:applications")
