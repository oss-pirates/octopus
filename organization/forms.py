from octopus.forms import HistoryForm

from . import config
from .models import Team


class HistoryTeamForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Team

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "parent" in self.fields:
            self.fields["parent"].required = True

    def clean(self):
        cleaned_data = super().clean()
        type = cleaned_data.get("type")
        name = cleaned_data.get("name")
        team_config = config.TYPE_CONFIGS[type]

        if team_config.name_prefix:
            if not name.startswith(team_config.name_prefix):
                msg = f'Jméno týmu musí začínat na "{team_config.name_prefix}"'
                self.add_error("name", msg)

        parent = cleaned_data.get("parent")
        if parent and parent.type not in config.VALID_PARENT_TYPES[type]:
            msg = f'Tým typu "{type}" nemůže být zařazen pod "{parent.name}"'
            self.add_error("type", msg)
