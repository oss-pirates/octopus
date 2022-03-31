from datetime import date

from dal import autocomplete

from .models import CandidatesList, ElectionParty


class CandidatesListAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = CandidatesList.objects.all()
        if self.q:
            qs = qs.filter(title__istartswith=self.q)
        else:
            qs = qs.filter(election__year__gte=date.today().year)
        return qs


class NominatedByAutocomplete(autocomplete.Select2QuerySetView):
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
