from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from applications.filters import (
    ApplicationDistrictListFilter,
    ApplicationRegionListFilter,
)
from octopus.utils import DropdownRelatedListFilter
from organization.filters import TeamDistrictListFilter, TeamRegionListFilter

from .models import Candidate, CandidatesList, Election


@admin.register(Election)
class ElectionAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True

    list_display = ("type", "year")
    list_filter = ("type", "year")


@admin.register(CandidatesList)
class CandidatesListAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True

    list_display = (
        "title",
        "election",
        "elected_num",
        "substitutes_num",
        "team_name",
    )

    list_select_related = ("election", "team__region")

    list_filter = (
        ("election", DropdownRelatedListFilter),
        "election__type",
        "election__year",
        # TODO refactor filters
        ApplicationRegionListFilter,
        ApplicationDistrictListFilter,
    )

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name(self, obj):
        return obj.team.full_name()


@admin.register(Candidate)
class CandidateAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True
