from datetime import date

from dal import autocomplete
from django.db.models import Q

from octopus.utils import AutocompleteCheckMixin

from .models import Candidate, CandidatesList, Election, ElectionParty


class ElectionAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        return Election.objects.filter(year__gte=date.today().year)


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
        return ElectionParty.objects.filter(can_affiliate=True)
