from dal import autocomplete
from django import forms

from octopus.utils import OctopusAdminMarkdownxWidget

from .models import Comment, DatedNote


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = "__all__"
        widgets = {
            "text": OctopusAdminMarkdownxWidget(attrs={"rows": 5, "cols": 40}),
        }


class DatedNoteForm(forms.ModelForm):
    class Meta:
        model = DatedNote
        fields = "__all__"
        widgets = {
            "text": OctopusAdminMarkdownxWidget(attrs={"rows": 5, "cols": 40}),
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }
