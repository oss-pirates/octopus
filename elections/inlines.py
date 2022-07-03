from django.contrib import admin

from .config import INDEPENDENT_PARTY_SHORTCUT
from .models import CandidatesList, CandidatesListParty


class CandidatesListPartyInline(admin.TabularInline):
    model = CandidatesListParty
    extra = 0
    fields = ["order", "election_party", "eligible_person_name", "eligible_person_job"]
    readonly_fields = ["election_party"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.exclude(election_party__shortcut=INDEPENDENT_PARTY_SHORTCUT)

    def has_view_permission(self, request, obj=None):
        return True

    def has_change_permission(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return "parties" in gconfig.get_editable_fields(CandidatesList)

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
