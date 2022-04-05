from dal import autocomplete
from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple

from .models import Candidate, CandidatesList, Election, ElectionParty


class CandidatesListForm(forms.ModelForm):
    parties = forms.ModelMultipleChoiceField(
        label="navrhující strany a hnutí",
        queryset=ElectionParty.objects.filter(can_nominate=True),
        initial=[ElectionParty.objects.first()],
        widget=FilteredSelectMultiple(
            verbose_name="navrhující strany a hnutí", is_stacked=False
        ),
    )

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
        parties = cleaned_data.get("parties")

        if (
            type == CandidatesList.PARTIES_AND_INDEPENDENT
            and election.type != Election.MUNICIPAL
        ):
            msg = "Sdružení stran a nezávislých kandidátů je možné pouze v komunálních volbách."
            self.add_error("type", msg)

        if type == CandidatesList.SOLO and parties and len(parties) > 1:
            msg = "Na samostatné kandidátní listině nemůže být více než jedna navrhující strana či hnutí."
            self.add_error("parties", msg)

        if type == CandidatesList.COALITION and parties and len(parties) < 2:
            msg = "Na koaliční kandidátní listinu vyberte alespoň dvě navrhující strany či hnutí."
            self.add_error("parties", msg)

        if (
            type == CandidatesList.PARTIES_AND_INDEPENDENT
            and parties
            and len(parties) < 2
        ):
            msg = "Na sdružení stran a nezávislých kandidátů vyberte alespoň dvě navrhující strany či hnutí."
            self.add_error("parties", msg)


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
            "nominated_by": autocomplete.ModelSelect2(
                url="admin:nominated_by_autocomplete",
                attrs={"data-minimum-results-for-search": 10, "class": "wide-input"},
                forward=["candidates_list"],
            ),
            "affiliation": autocomplete.ModelSelect2(
                url="admin:affiliation_autocomplete",
                attrs={"data-minimum-results-for-search": 10, "class": "wide-input"},
            ),
        }

    class Media:
        js = ("admin/js/candidate_form_extra.js",)

    def clean(self):
        cleaned_data = super().clean()

        candidates_list = cleaned_data.get("candidates_list")
        nominated_by = cleaned_data.get("nominated_by")
        if nominated_by and nominated_by not in candidates_list.parties.all():
            msg = "Navrhující strana či sdružení není součástí kandidátní listiny."
            self.add_error("nominated_by", msg)

        person = cleaned_data.get("person")
        first_name = cleaned_data.get("first_name")
        last_name = cleaned_data.get("last_name")
        if "first_name" in self.fields and not person and not first_name:
            self.add_error("first_name", "Jméno je třeba vyplnit.")
        if "last_name" in self.fields and not person and not last_name:
            self.add_error("last_name", "Příjmení je třeba vyplnit.")
