import re

from dal import autocomplete
from django import forms
from django.core.exceptions import ValidationError

from octopus.forms import HistoryForm
from octopus.utils import get_verbose_name
from sync.zulip_utils import get_zulip_streams_choices

from . import config
from .models import Group, GroupConfig, Team, TeamMembership


class HistoryTeamForm(HistoryForm):
    zulip_id = autocomplete.Select2ListChoiceField(
        label=get_verbose_name(Team, "zulip_id"),
        choice_list=get_zulip_streams_choices,
        widget=autocomplete.ListSelect2(url="admin:zulip_channels_autocomplete"),
        required=False,
    )

    class Meta(HistoryForm.Meta):
        model = Team
        widgets = {
            "parent": autocomplete.ModelSelect2(
                url="admin:team_with_parent_admined_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "type": autocomplete.ListSelect2(
                url="admin:team_subtypes_autocomplete",
                attrs={"data-minimum-results-for-search": 10},
                forward=["parent"],
            ),
        }

    class Media:
        js = ("admin/js/team_form_extra.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "parent" in self.fields:
            self.fields["parent"].required = True

    def clean(self):
        cleaned_data = super().clean()
        if self.instance.id:
            type = self.instance.type
        else:
            type = cleaned_data.get("type")

        name = cleaned_data.get("name")
        team_config = config.TYPE_CONFIGS[type]

        if name and team_config.name_prefix:
            if not name.startswith(team_config.name_prefix):
                msg = f'Jméno týmu musí začínat na "{team_config.name_prefix}"'
                self.add_error("name", msg)

        parent = cleaned_data.get("parent")
        if parent and parent.type not in config.VALID_PARENT_TYPES[type]:
            msg = f'Tým typu "{type}" nemůže být zařazen pod "{parent.name}"'
            self.add_error("type", msg)

    def clean_zulip_id(self):
        return self.cleaned_data["zulip_id"] or None

    def clean_shortcut_part(self):
        value = self.cleaned_data["shortcut_part"]

        if value and not re.fullmatch(r"[a-zA-Z0-9-]+", value):
            raise ValidationError(
                "Specifická část zkratky může obsahovat pouze písmena, čísla a „-“."
            )

        if value and value.startswith("-") or value.endswith("-"):
            raise ValidationError(
                "Specifická část zkratky nemůže začínat nebo končit znakem „-“."
            )

        return value


class TeamMembershipForm(forms.ModelForm):
    class Meta:
        model = TeamMembership
        fields = "__all__"
        widgets = {
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "team": autocomplete.ModelSelect2(
                url="admin:team_has_editable_members_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "role": autocomplete.ListSelect2(
                url="admin:team_membership_role_autocomplete",
                attrs={"data-minimum-results-for-search": 10},
                forward=["team"],
            ),
        }

    class Media:
        js = ("admin/js/team_membership_form_extra.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "role" in self.initial:
            team = Team.objects.get(id=self.initial["team"])
            self.fields["role"].choices = team.available_roles_choices
        if "expected_end_at" in self.fields:
            self.fields["expected_end_at"].help_text = (
                "očekávaný konec mandátu u volených funkcí apod."
            )
        if "started_at" in self.fields:
            self.fields["started_at"].help_text = "prázdná hodnota znamená „odjakživa“"
        if "ended_at" in self.fields:
            self.fields["ended_at"].help_text = "prázdná hodnota znamená „do nekonečna“"
        if "started_url" in self.fields:
            self.fields["started_url"].help_text = "odkaz na hlasování o přijetí apod."

    def clean(self):
        cleaned_data = super().clean()
        started_at = cleaned_data.get("started_at")
        ended_at = cleaned_data.get("ended_at")

        if started_at is not None and ended_at is not None and started_at > ended_at:
            self.add_error("started_at", "Datum začátku je větší než datum konce.")
            self.add_error("ended_at", "Datum začátku je větší než datum konce.")

        if self.instance.id:
            team = self.instance.team
            person = self.instance.person
            role = self.instance.role
            exclude_id = self.instance.id
        else:
            team = cleaned_data.get("team")
            person = cleaned_data.get("person")
            role = cleaned_data.get("role")
            exclude_id = None

        if TeamMembership.has_collision(
            team, person, role, started_at, ended_at, exclude_id
        ):
            role_name = team.available_roles[role][0]
            start = started_at.strftime("%d.%m.%Y") if started_at else "-∞"
            end = ended_at.strftime("%d.%m.%Y") if ended_at else "+∞"
            msg = (
                f"Osoba „{person}“ již je členem týmu „{team}“ v roli „{role_name}“ "
                f"v intervalu zadaného data začátku a konce: {start} až {end}"
            )
            raise ValidationError(msg)

        return cleaned_data


class HistoryGroupForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Group

    def clean(self):
        cleaned_data = super().clean()

        sync_to_forum = cleaned_data.get("sync_to_forum")
        if self.instance.id:
            if self.instance.management == Group.Management.FORUM and sync_to_forum:
                msg = "Nelze do fóra synchronizovat skupinu spravovanou ve fóru."
                self.add_error("sync_to_forum", msg)

        sync_to_nextcloud = cleaned_data.get("sync_to_nextcloud")
        sync_to_keycloak = cleaned_data.get("sync_to_keycloak")
        rejman_code = cleaned_data.get("rejman_code")

        if sync_to_nextcloud and not rejman_code:
            msg = "Nelze do Mraku synchronizovat skupinu bez Rejmanova kódu."
            self.add_error("sync_to_nextcloud", msg)

        if sync_to_keycloak and not rejman_code:
            msg = "Nelze do SSO synchronizovat skupinu bez Rejmanova kódu."
            self.add_error("sync_to_keycloak", msg)


class GroupConfigForm(forms.ModelForm):
    class Meta:
        model = GroupConfig
        fields = "__all__"
        widgets = {
            "team": autocomplete.ModelSelect2(
                url="admin:team_with_parent_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        bound_roles_json = cleaned_data.get("bound_roles_json")
        for r in bound_roles_json:
            if r["role"] == config.JSON_ANY:
                continue
            team_config = config.TYPE_CONFIGS[r["type"]]
            if r["role"] not in team_config.roles:
                self.add_error(
                    "bound_roles_json",
                    f"Tým typu „{team_config.name}“ nemá roli „{r['role']}“.",
                )

        precondition_roles_json = cleaned_data.get("precondition_roles_json")
        for r in precondition_roles_json:
            if r["role"] == config.JSON_ANY:
                continue
            team_config = config.TYPE_CONFIGS[r["type"]]
            if r["role"] not in team_config.roles:
                self.add_error(
                    "precondition_roles_json",
                    f"Tým typu „{team_config.name}“ nemá roli „{r['role']}“.",
                )

        team_type = cleaned_data.get("team_type")
        team = cleaned_data.get("team")

        if team and team_type or not team and not team_type:
            self.add_error("team_type", "Zvol typ týmu nebo tým.")
            self.add_error("team", "Zvol typ týmu nebo tým.")

    def clean_shortcut_part(self):
        value = self.cleaned_data["shortcut_part"]
        if value:
            value = value.lower()

            if not re.fullmatch(r"[a-z0-9-]+", value):
                raise ValidationError(
                    "Specifická část zkratky může obsahovat pouze písmena, čísla a „-“."
                )

            if value.startswith("-") or value.endswith("-"):
                raise ValidationError(
                    "Specifická část zkratky nemůže začínat nebo končit znakem „-“."
                )

        return value
