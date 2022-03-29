from dal import autocomplete
from django import forms

from .models import Candidate, CandidatesList, Election


class CandidatesListForm(forms.ModelForm):
    class Meta:
        model = CandidatesList
        fields = "__all__"
        widgets = {
            "team": autocomplete.ModelSelect2(
                url="admin:regions_and_districts_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        type = cleaned_data.get("type")
        election = cleaned_data.get("election")
        if (
            type == CandidatesList.PARTIES_AND_INDEPENDENT
            and election.type != Election.MUNICIPAL
        ):
            msg = "Sdružení stran a nezávislých kandidátů je možné pouze v komunálních volbách."
            self.add_error("type", msg)


class CandidateForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = "__all__"
        widgets = {
            "candidates_list": autocomplete.ModelSelect2(
                url="admin:candidates_list_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "person": autocomplete.ModelSelect2(
                url="admin:members_supporters_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    class Media:
        js = ("admin/js/candidate_form_extra.js",)
