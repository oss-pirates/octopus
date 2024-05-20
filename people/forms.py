from datetime import date

from dal import autocomplete
from django import forms
from django.contrib.admin.widgets import AdminDateWidget
from django.core.exceptions import ValidationError

from octopus.forms import HistoryForm
from organization.models import Team

from .models import (
    MemberProxy,
    NewPersonProxy,
    Person,
    PersonContactsProxy,
    PersonEvent,
    SupporterProxy,
    UsernameLock,
)


class HistoryPersonForm(HistoryForm, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = Person
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
            "nalodeni_tags": autocomplete.TaggitSelect2(
                url="admin:person_nalodeni_tags", attrs={"class": "wide-input"}
            ),
            "skill_tags": autocomplete.TaggitSelect2(
                url="admin:person_skill_tags", attrs={"class": "wide-input"}
            ),
        }


class MemberProxyForm(HistoryForm, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = MemberProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
            "nalodeni_tags": autocomplete.TaggitSelect2(
                url="admin:person_nalodeni_tags", attrs={"class": "wide-input"}
            ),
            "skill_tags": autocomplete.TaggitSelect2(
                url="admin:person_skill_tags", attrs={"class": "wide-input"}
            ),
        }


class SupporterProxyForm(HistoryForm, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = SupporterProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
            "nalodeni_tags": autocomplete.TaggitSelect2(
                url="admin:person_nalodeni_tags", attrs={"class": "wide-input"}
            ),
            "skill_tags": autocomplete.TaggitSelect2(
                url="admin:person_skill_tags", attrs={"class": "wide-input"}
            ),
        }


class NewPersonProxyForm(HistoryForm, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = NewPersonProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
            "nalodeni_tags": autocomplete.TaggitSelect2(
                url="admin:person_nalodeni_tags", attrs={"class": "wide-input"}
            ),
            "skill_tags": autocomplete.TaggitSelect2(
                url="admin:person_skill_tags", attrs={"class": "wide-input"}
            ),
        }


class PersonContactsProxyForm(HistoryForm, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = PersonContactsProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
            "nalodeni_tags": autocomplete.TaggitSelect2(
                url="admin:person_nalodeni_tags", attrs={"class": "wide-input"}
            ),
            "skill_tags": autocomplete.TaggitSelect2(
                url="admin:person_skill_tags", attrs={"class": "wide-input"}
            ),
        }


class TeamModelChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.full_name()


class PersonTransferForm(forms.Form):
    home_team = TeamModelChoiceField(
        label="domácí sdružení",
        queryset=Team.objects.live()
        .filter(type__in=[Team.Type.KS, Team.Type.MS])
        .select_related("region")
        .order_by("parent__name", "name"),
        empty_label="--- vyberte oblastní sdružení ---",
    )

    class Media:
        css = {"all": ("/static/admin/css/vendor/select2/select2.css",)}
        js = ("/static/admin/js/vendor/select2/select2.full.js",)


class GuestMembershipForm(forms.Form):
    guest_team = TeamModelChoiceField(
        label="Hostující sdružení",
        queryset=Team.objects.live()
        .filter(type__in=[Team.Type.KS, Team.Type.MS])
        .select_related("region")
        .order_by("parent__name", "name"),
        empty_label="--- vyberte oblastní sdružení ---",
    )
    note = forms.CharField(
        label="Poznámka",
        required=False,
        widget=forms.TextInput(attrs={"class": "wide-input"}),
    )
    started_at = forms.DateField(
        label="Začátek hostování", required=True, widget=AdminDateWidget()
    )

    class Media:
        css = {"all": ("/static/admin/css/vendor/select2/select2.css",)}
        js = ("/static/admin/js/vendor/select2/select2.full.js",)


class ChangeUsernameForm(HistoryForm):
    new_username = forms.CharField(label="uživatelské jméno", required=True)
    send_notification = forms.BooleanField(
        label="Oznámit změnu emailem", required=False, initial=True
    )
    lock_old_username = forms.BooleanField(
        label="Obsadit původní uživatelské jméno",
        required=False,
        initial=False,
    )

    class Meta(HistoryForm.Meta):
        model = Person
        fields = ["id"]


class ChangeUsernameWithAliasForm(ChangeUsernameForm):
    create_alias = forms.BooleanField(
        label="Vytvořit emailový alias na původní uživatelské jméno",
        required=False,
        initial=True,
    )

    def clean(self):
        cleaned_data = super().clean()
        lock_old_username = cleaned_data.get("lock_old_username")
        create_alias = cleaned_data.get("create_alias")

        if create_alias and not lock_old_username:
            self.add_error(
                "lock_old_username",
                "Při vytváření aliasu na staré uživatelské jméno je třeba ho obsadit.",
            )


class AnonymizePersonForm(HistoryForm):
    confirm = forms.BooleanField(
        label="Potvrzuji, že chci provést anonymizaci", required=True, initial=False
    )

    class Meta(HistoryForm.Meta):
        model = Person
        fields = ["id"]


class DeletePersonForm(HistoryForm):
    confirm = forms.BooleanField(
        label="Potvrzuji, že chci smazat osobu ze systémů", required=True, initial=False
    )

    class Meta(HistoryForm.Meta):
        model = Person
        fields = ["id"]


class PersonReactivateForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Person
        fields = ["id"]


class PersonEventForm(forms.ModelForm):
    class Meta:
        model = PersonEvent
        fields = "__all__"

    def clean_date(self):
        value = self.cleaned_data["date"]
        if value > date.today():
            raise ValidationError("Nelze zadávat události osoby v budoucnosti.")
        return value


class UsernameLockForm(forms.ModelForm):
    class Meta:
        model = UsernameLock
        fields = "__all__"
        widgets = {
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "email_account": autocomplete.ModelSelect2(
                url="admin:email_account_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    def clean_username(self):
        value = self.cleaned_data["username"]
        if Person.objects.filter(username_clean=value.lower()).exists():
            raise ValidationError("Užvatelské jméno používá nějaká osoba.")
        return value
