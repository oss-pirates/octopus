from octopus.forms import HistoryForm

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
