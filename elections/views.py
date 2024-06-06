import logging
from datetime import date
from types import SimpleNamespace

from dal import autocomplete
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import TemplateView
from django.views.generic.detail import SingleObjectMixin
from django_weasyprint import WeasyTemplateResponseMixin

from octopus.utils import AutocompleteCheckMixin

from .models import Candidate, CandidatesList, Election, ElectionParty

logger = logging.getLogger()


class ElectionAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        return Election.objects.filter(is_actual=True)


class CandidatesListAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = CandidatesList.objects.select_related("election")

        if self.forwarded.get("limit_candidate_add", False):
            gconfig = self.request.user.get_active_group_config()

            if gconfig.limit_change_by_region(Candidate):
                regions = self.request.user.get_active_regions()
                qs = qs.filter(Q(team__in=regions) | Q(team__region__in=regions))

            elif gconfig.limit_change_by_region_only(Candidate):
                qs = qs.filter(team__in=self.request.user.get_active_regions())

            elif gconfig.limit_change_by_district(Candidate):
                qs = qs.filter(team__in=self.request.user.get_active_districts())

        if self.q:
            qs = qs.filter(location__icontains=self.q)
        else:
            qs = qs.filter(election__year__gte=date.today().year)

        return qs


class NominatedByAutocomplete(AutocompleteCheckMixin, autocomplete.Select2QuerySetView):
    def get_queryset(self):
        candidates_list_id = self.forwarded.get("candidates_list", None)
        if candidates_list_id:
            return ElectionParty.objects.filter(
                candidateslist=CandidatesList.objects.get(id=candidates_list_id)
            )
        return ElectionParty.objects.none()


class AffiliationAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = ElectionParty.objects.filter(can_affiliate=True)
        if self.q:
            qs = qs.filter(Q(name__icontains=self.q) | Q(shortcut__icontains=self.q))
        return qs


class CandidateDeclarationPdfView(WeasyTemplateResponseMixin, TemplateView):
    def get_template_names(self):
        if self.candidate.candidates_list.election.type == Election.Type.MUNICIPAL:
            return ["admin/candidate_declaration_pdf_municipal.html"]
        if self.candidate.candidates_list.election.type == Election.Type.EUROPEAN:
            return ["admin/candidate_declaration_pdf_european.html"]
        if self.candidate.candidates_list.election.type == Election.Type.REGIONAL:
            return ["admin/candidate_declaration_pdf_regional.html"]
        raise NotImplementedError()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["candidate"] = self.candidate
        return context

    def get_pdf_filename(self):
        return self.candidate.get_declaration_pdf_filename()

    def get_candidate(self):
        return Candidate.objects.select_related(
            "person", "candidates_list", "nominated_by"
        ).get(id=self.kwargs["id"])

    def get(self, request, *args, **kwargs):
        if "empty" in kwargs:
            param = request.GET.get("type", "municipal_pirate")
            if param == "municipal_pirate":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.MUNICIPAL)
                    ),
                    is_nominated_by_pirates=True,
                    is_photo_and_profile_mandatory=True,
                    get_declaration_pdf_filename=lambda: "prohlaseni_komunal_pirati.pdf",
                )
            elif param == "municipal_pirate_down":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.MUNICIPAL)
                    ),
                    is_nominated_by_pirates=True,
                    is_photo_and_profile_mandatory=False,
                    get_declaration_pdf_filename=lambda: "prohlaseni_komunal_pirati_dole.pdf",
                )
            elif param == "municipal_others":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.MUNICIPAL)
                    ),
                    is_nominated_by_pirates=False,
                    is_photo_and_profile_mandatory=False,
                    get_declaration_pdf_filename=lambda: "prohlaseni_komunal_ostatni.pdf",
                )
            elif param == "european":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.EUROPEAN)
                    ),
                    get_declaration_pdf_filename=lambda: "prohlaseni_ep.pdf",
                )
            elif param == "regional":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.REGIONAL)
                    ),
                    is_nominated_by_pirates=True,
                    get_declaration_pdf_filename=lambda: "prohlaseni_kraje.pdf",
                )
            elif param == "regional_others":
                self.candidate = SimpleNamespace(
                    candidates_list=SimpleNamespace(
                        election=SimpleNamespace(type=Election.Type.REGIONAL)
                    ),
                    get_declaration_pdf_filename=lambda: "prohlaseni_kraje_ostatni.pdf",
                )
            else:
                messages.warning(self.request, "Chybný parametr.")
                return redirect(reverse("admin:index"))

            return super().get(request, *args, **kwargs)

        try:
            self.candidate = self.get_candidate()
        except Candidate.DoesNotExist:
            logger.exception("Candidate does not exists.")
            messages.warning(self.request, "Kandidát neexistuje.")
            return redirect(reverse("admin:elections_candidate_changelist"))

        if not self.candidate.can_print_declaration(request.user):
            messages.warning(self.request, "Nedostatečné oprávnění pro tisk.")
            return redirect(
                reverse("admin:elections_candidate_change", args=(self.candidate.id,))
            )

        return super().get(request, *args, **kwargs)


class CandidatesListPrintView(SingleObjectMixin, TemplateView):
    template_name = "admin/candidates_list_print.html"
    model = CandidatesList

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.election.type in [
            Election.Type.MUNICIPAL,
            Election.Type.EUROPEAN,
            Election.Type.REGIONAL,
        ]:
            messages.warning(
                self.request,
                "Zatím lze tisknout pouze kandidátní listiny do komunálních, krajských a evropských voleb.",
            )
            return redirect(
                reverse("admin:elections_candidateslist_change", args=(self.object.id,))
            )
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(self.kwargs["admin_site"].each_context(self.request))
        context["title"] = "kandidátní listina: tisk"
        context["candidates_list"] = self.object
        context["list_missing"] = self.object.missing_info_for_print()

        context["candidates_missing"] = []
        for candidate in self.object.get_candidates_for_print():
            missing = candidate.missing_info_for_print()
            if missing:
                context["candidates_missing"].append((candidate, missing))

        return context


class CandidatesListPdfView(
    WeasyTemplateResponseMixin, SingleObjectMixin, TemplateView
):
    model = CandidatesList

    def get_template_names(self):
        if self.object.election.type == Election.Type.MUNICIPAL:
            return ["admin/candidates_list_pdf_municipal.html"]
        if self.object.election.type == Election.Type.EUROPEAN:
            return ["admin/candidates_list_pdf_european.html"]
        if self.object.election.type == Election.Type.REGIONAL:
            return ["admin/candidates_list_pdf_regional.html"]
        raise NotImplementedError()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["candidates_list"] = self.object
        return context

    def get_pdf_filename(self):
        return self.object.get_pdf_filename()

    def get(self, request, *args, **kwargs):
        self.object = self.get_object()
        if not self.object.election.type in [
            Election.Type.MUNICIPAL,
            Election.Type.EUROPEAN,
            Election.Type.REGIONAL,
        ]:
            messages.warning(
                self.request,
                "Zatím lze tisknout pouze kandidátní listiny do komunálních, krajských a evropských voleb.",
            )
            return redirect(
                reverse("admin:elections_candidateslist_change", args=(self.object.id,))
            )
        return super().get(request, *args, **kwargs)
