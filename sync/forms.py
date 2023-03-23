from dal import autocomplete
from django import forms

from .models import MailtrainTeamShare


class MailtrainTeamShareForm(forms.ModelForm):
    class Meta:
        model = MailtrainTeamShare
        fields = "__all__"
        widgets = {
            "team": autocomplete.ModelSelect2(
                url="admin:team_with_parent_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }
