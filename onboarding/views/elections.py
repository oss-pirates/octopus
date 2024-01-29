from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.views.generic import TemplateView

from ..forms import CandidateDeclarationForm, CandidateOccupationForm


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
            prefix = self.make_form_prefix("D", candidate)
            if prefix in request.POST:
                form = CandidateDeclarationForm(
                    request.POST, request.FILES, instance=candidate, prefix=prefix
                )
                if form.is_valid():
                    if form.has_changed():
                        if candidate.is_declaration_file_ok:
                            messages.warning(
                                request, "Již máme potvrzený scan prohlášení."
                            )
                        else:
                            form.save()
                            messages.success(request, "Scan prohlášení byl uložen.")

            prefix = self.make_form_prefix("O", candidate)
            if prefix in request.POST:
                form = CandidateOccupationForm(
                    request.POST, instance=candidate, prefix=prefix
                )
                if form.is_valid():
                    if form.has_changed():
                        form.save()
                        messages.success(request, "Povolání bylo uloženo.")

        return redirect("onboarding:elections")
