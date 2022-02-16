from datetime import date

from dal import autocomplete

from .models import CandidatesList


class CandidatesListAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = CandidatesList.objects.all()
        if self.q:
            qs = qs.filter(title__istartswith=self.q)
        else:
            qs = qs.filter(election__year__gte=date.today().year)
        return qs
