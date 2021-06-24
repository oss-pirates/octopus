from dal import autocomplete
from django import forms

from octopus.forms import HistoryForm
from organization.models import Team

from .models import MemberProxy, Person, SupporterProxy


class HistoryPersonForm(autocomplete.FutureModelForm, HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Person
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person-problem-tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person-system-tags", attrs={"class": "wide-input"}
            ),
        }


class MemberProxyForm(autocomplete.FutureModelForm, HistoryForm):
    class Meta(HistoryForm.Meta):
        model = MemberProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person-problem-tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person-system-tags", attrs={"class": "wide-input"}
            ),
        }


class SupporterProxyForm(autocomplete.FutureModelForm, HistoryForm):
    class Meta(HistoryForm.Meta):
        model = SupporterProxy
        widgets = {
            "problem_tags": autocomplete.TaggitSelect2(
                url="admin:person-problem-tags", attrs={"class": "wide-input"}
            ),
            "system_tags": autocomplete.TaggitSelect2(
                url="admin:person-system-tags", attrs={"class": "wide-input"}
            ),
        }


class TeamModelChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.full_name()


class PersonTransferForm(forms.Form):
    home_team = TeamModelChoiceField(
        label="domácí sdružení",
        queryset=Team.objects.live()
        .filter(type__in=[Team.KS, Team.MS])
        .order_by("parent__name", "name"),
        empty_label="--- vyberte oblastní sdružení ---",
    )

    class Media:
        css = {"all": ("/static/admin/css/vendor/select2/select2.css",)}
        js = (
            "/static/admin/js/vendor/jquery/jquery.js",
            "/static/admin/js/vendor/select2/select2.full.js",
        )
