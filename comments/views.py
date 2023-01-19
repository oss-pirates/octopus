from dal import autocomplete
from django.contrib.auth import get_user_model


class CommentAuthorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = get_user_model().objects.exclude(comment=None)
        if self.q:
            qs = qs.search(self.q)
        return qs


class DatedNoteAuthorAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = get_user_model().objects.exclude(datednote=None)
        if self.q:
            qs = qs.search(self.q)
        return qs
