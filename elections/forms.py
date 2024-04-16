import math

from dal import autocomplete, forward
from django import forms
from django.contrib.admin.widgets import FilteredSelectMultiple
from django.utils.safestring import mark_safe

from organization.models import Team

from .config import INDEPENDENT_PARTY_SHORTCUT
from .models import Candidate, CandidatesList, Election, ElectionParty


class CandidatesListForm(forms.ModelForm):
    parties = forms.ModelMultipleChoiceField(
        label="navrhující strany a hnutí",
        queryset=ElectionParty.objects.available().filter(can_nominate=True),
        required=False,
        widget=FilteredSelectMultiple(
            verbose_name="navrhující strany a hnutí", is_stacked=False
        ),
    )

    class Meta:
        model = CandidatesList
        fields = "__all__"
        widgets = {
            "election": autocomplete.ModelSelect2(
                url="admin:election_autocomplete",
                attrs={"data-minimum-results-for-search": 10},
            ),
            "team": autocomplete.ModelSelect2(
                url="admin:regions_and_districts_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "limit_candidates_list_add"),),
            ),
            "type": autocomplete.ListSelect2(
                attrs={"data-minimum-results-for-search": 10},
            ),
            "agent": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "exclude_dead"),),
            ),
            "agent_substitute": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "exclude_dead"),),
            ),
            "title": forms.TextInput(attrs={"class": "wide-input"}),
            "official_location": forms.TextInput(attrs={"class": "wide-input"}),
        }

    class Media:
        js = ("admin/js/candidates_list_form_extra.js",)

    def clean(self):
        cleaned_data = super().clean()

        type = cleaned_data.get("type")
        location = cleaned_data.get("location")
        parties = cleaned_data.get("parties")
        elected_num = cleaned_data.get("elected_num")
        substitutes_num = cleaned_data.get("substitutes_num")
        extended_head_num = cleaned_data.get("extended_head_num")

        if extended_head_num:
            expected_head = math.ceil(elected_num / 7)
            if extended_head_num <= expected_head:
                msg = f"Zvýšený počet čelních kandidátů musí být větší než 1/7 volených míst (více než {expected_head})."
                self.add_error("extended_head_num", msg)

        if self.instance.id:
            election = self.instance.election
            team = self.instance.team
        else:
            election = cleaned_data.get("election")
            team = cleaned_data.get("team")

        if "substitutes_num" in self.fields:
            if (
                election
                and election.type == Election.Type.MUNICIPAL
                and substitutes_num > 0
            ):
                if elected_num > 7:
                    msg = "V komunálních volbách je možné mít náhradníky pouze na kandidátkách do 7 volených míst."
                    self.add_error("substitutes_num", msg)
                else:
                    max_substitutes = math.floor(elected_num / 3)
                    if substitutes_num > max_substitutes:
                        msg = f"Počet náhradníků přesahuje povolený počet 1/3 volených míst zaokrouhlených dolů (pro {elected_num} kandidátů je to {max_substitutes})."
                        self.add_error("substitutes_num", msg)

        if election and election.type != Election.Type.MUNICIPAL and parties:
            for party in parties:
                if party.shortcut == INDEPENDENT_PARTY_SHORTCUT:
                    msg = f"„{party}“ lze zvolit pouze v komunálních volbách."
                    self.add_error("parties", msg)

        if election and election.type in [
            Election.Type.MUNICIPAL,
            Election.Type.SENATE,
            Election.Type.REGIONAL,
            Election.Type.PARLIMENT,
        ]:
            if not location:
                msg = f"Pro volby typu „{election.get_type_display()}“ je třeba zadat místo."
                self.add_error("location", msg)
            if not team:
                msg = f"Pro volby typu „{election.get_type_display()}“ je třeba zadat oblastní sdružení."
                self.add_error("team", msg)

        if (
            election
            and election.type
            in [
                Election.Type.SENATE,
                Election.Type.REGIONAL,
                Election.Type.PARLIMENT,
            ]
            and team
            and team.type != Team.Type.KS
        ):
            msg = f"Ve volbách typu „{election.get_type_display()}“ sestavují kandidátní listiny krajská sdružení."
            self.add_error("team", msg)

        if type == CandidatesList.Type.INDEPENDENT and election.type not in [
            Election.Type.SENATE,
            Election.Type.PRESIDENT,
        ]:
            msg = "Kandidátní listina typu nezávislý kandidát může být pouze v senátních a prezidentských volbách."
            self.add_error("type", msg)

        if type == CandidatesList.Type.INDEPENDENT and parties:
            msg = "Na kandidátní listině nezávislého kandidáta se nevybírá navrhující strana či hnutí."
            self.add_error("parties", msg)

        if type == CandidatesList.Type.SOLO:
            if not parties or parties and len(parties) != 1:
                msg = "Na samostatné kandidátní listině musí být právě jedna navrhující strana či hnutí."
                self.add_error("parties", msg)

        if type == CandidatesList.Type.COALITION:
            if not parties or parties and len(parties) < 2:
                msg = "Na koaliční kandidátní listinu vyberte alespoň dvě navrhující strany či hnutí."
                self.add_error("parties", msg)

        if "parties" in self.fields:
            if self.instance.id:
                used_parties = ElectionParty.objects.filter(
                    id__in=self.instance.candidate_set.values_list(
                        "nominated_by_id", flat=True
                    )
                )
                for party in set(used_parties) - set(parties):
                    msg = f"Stranu či hnutí „{party}“ nelze odebrat, protože již navrhuje kandidáty na listině."
                    self.add_error("parties", msg)

        agent = cleaned_data.get("agent")
        agent_substitute = cleaned_data.get("agent_substitute")
        if agent and agent == agent_substitute:
            msg = "Nemůže být stejná osoba jako zmocněnec."
            self.add_error("agent_substitute", msg)


class CandidateForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = "__all__"
        widgets = {
            "candidates_list": autocomplete.ModelSelect2(
                url="admin:candidates_list_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "limit_candidate_add"),),
            ),
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "exclude_dead"),),
            ),
            "nominated_by": autocomplete.ModelSelect2(
                url="admin:nominated_by_autocomplete",
                attrs={"data-minimum-results-for-search": 10, "class": "wide-input"},
                forward=("candidates_list",),
            ),
            "affiliation": autocomplete.ModelSelect2(
                url="admin:affiliation_autocomplete",
                attrs={"data-minimum-results-for-search": 10, "class": "wide-input"},
            ),
            "occupation": forms.TextInput(attrs={"class": "wide-input"}),
            "permanent_address": forms.TextInput(attrs={"class": "wide-input"}),
        }

    class Media:
        js = ("admin/js/candidate_form_extra.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.id:
            # Because of forwarding value to nominated_by autocomplete we need
            # candidates_list in form. So it's disabled instead of readonly.
            if "candidates_list" in self.fields:
                self.fields["candidates_list"].disabled = True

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


class ElectionPartyForm(forms.ModelForm):
    class Meta:
        model = ElectionParty
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "mvcr_id" in self.fields:
            self.fields["mvcr_id"].help_text = mark_safe(
                'najdete v <a href="https://aplikace.mvcr.cz/seznam-politickych-stran/">Rejstříku politických stran a politických hnutí</a>'
            )

    def clean(self):
        cleaned_data = super().clean()

        name = cleaned_data.get("name")
        shortcut = cleaned_data.get("shortcut")

        name_collision = ElectionParty.objects.exclude(is_terminated=True).filter(
            name=name
        )
        shortcut_collision = ElectionParty.objects.exclude(is_terminated=True).filter(
            shortcut=shortcut
        )
        if self.instance.id:
            name_collision = name_collision.exclude(id=self.instance.id)
            shortcut_collision = shortcut_collision.exclude(id=self.instance.id)

        if name_collision.exists():
            self.add_error("name", "Název již používá jiná aktivní strana.")

        if shortcut_collision.exists():
            self.add_error("shortcut", "Zkratku již používá jiná aktivní strana.")
