from django.contrib import admin

from octopus.utils import DropdownListFilter, TeamExtrasMixin
from organization.filters import TeamAutocompleteFilter

from .forms import MailtrainTeamShareForm
from .models import MailtrainTeamShare


@admin.register(MailtrainTeamShare)
class MailtrainTeamShareAdmin(admin.ModelAdmin, TeamExtrasMixin):
    form = MailtrainTeamShareForm

    actions = None
    preserve_filters = True

    list_display = ("namespace_name", "team_link", "team_search_icon")

    list_select_related = ("team",)

    list_filter = (
        TeamAutocompleteFilter,
        "team__level",
        ("team__type", DropdownListFilter),
    )

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        return super().get_queryset(request)

    def get_fields(self, request, obj=None):
        if obj:
            return ("namespace_name", "team_link")
        return ("namespace_id", "team")
