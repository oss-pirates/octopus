from django import forms

from octopus.forms import HistoryForm
from organization.models import Team

from .models import MemberProxy, Person, SupporterProxy


class HistoryPersonForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Person


class MemberProxyForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = MemberProxy


class SupporterProxyForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = SupporterProxy


class TeamModelChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.full_name()


class PersonTransferForm(forms.Form):
    home_team = TeamModelChoiceField(
        label="domácí sdružení",
        queryset=Team.objects.filter(
            type__in=[Team.KS, Team.MS], is_terminated=False
        ).order_by("parent__name", "name"),
        empty_label="--- vyberte oblastní sdružení ---",
    )

    class Media:
        css = {"all": ("/static/admin/css/vendor/select2/select2.css",)}
        js = (
            "/static/admin/js/vendor/jquery/jquery.js",
            "/static/admin/js/vendor/select2/select2.full.js",
        )
