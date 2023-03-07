from dal import autocomplete
from django import forms
from django.contrib.admin.widgets import AdminDateWidget

from octopus.forms import HistoryForm
from organization.models import Team

from .models import MemberProxy, NewPersonProxy, Person, SupporterProxy


class HelpTextMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "username" in self.fields:
            help_text = "Změna se uloží také do Keycloaku a do Fóra."
            self.fields["username"].help_text = help_text


class HistoryPersonForm(HistoryForm, HelpTextMixin, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = Person
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
        }


class MemberProxyForm(HistoryForm, HelpTextMixin, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = MemberProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
        }


class SupporterProxyForm(HistoryForm, HelpTextMixin, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = SupporterProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
            ),
        }


class NewPersonProxyForm(HistoryForm, HelpTextMixin, autocomplete.FutureModelForm):
    class Meta(HistoryForm.Meta):
        model = NewPersonProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person_problem_tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person_system_tags", attrs={"class": "wide-input"}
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
        label="hostující sdružení",
        queryset=Team.objects.live()
        .filter(type__in=[Team.Type.KS, Team.Type.MS])
        .select_related("region")
        .order_by("parent__name", "name"),
        empty_label="--- vyberte oblastní sdružení ---",
    )
    note = forms.CharField(
        label="poznámka",
        required=False,
        widget=forms.TextInput(attrs={"class": "wide-input"}),
    )
    started_at = forms.DateField(label="datum", required=True, widget=AdminDateWidget())

    class Media:
        css = {"all": ("/static/admin/css/vendor/select2/select2.css",)}
        js = ("/static/admin/js/vendor/select2/select2.full.js",)
