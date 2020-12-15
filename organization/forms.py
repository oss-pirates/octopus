from octopus.forms import HistoryForm

from .models import Team


class HistoryTeamForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Team
