from dal import autocomplete
from django.db.models import Q
from django.utils.html import format_html

from elections.models import CandidatesList
from octopus.utils import AutocompleteCheckMixin

from .models import Group, GroupConfig, Team


class TeamWithParentAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Team.objects.all().select_related("parent__parent")
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs

    def get_result_label(self, item):
        if item.parent:
            if item.parent.parent and item.parent.type not in [
                Team.Type.KS,
                Team.Type.CEN,
            ]:
                return format_html(
                    '{} <span class="text-quiet">&nbsp;&lt;&nbsp; {} &nbsp;&lt;&nbsp; {}</span>',
                    item,
                    item.parent,
                    item.parent.parent,
                )
            return format_html(
                '{} <span class="text-quiet">&nbsp;&lt;&nbsp; {}</span>',
                item,
                item.parent,
            )
        return format_html("{}", item)


class TeamHasEditableMembersAutocomplete(TeamWithParentAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        qs = [t for t in qs if t.has_editable_members]
        return qs


class RegionsAndDistrictsAutocomplete(TeamWithParentAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        qs = qs.live().filter(type__in=[Team.Type.KS, Team.Type.MS])

        if self.forwarded.get("limit_candidates_list_add", False):
            gconfig = self.request.user.get_active_group_config()

            if gconfig.limit_change_by_region(CandidatesList):
                ids = [t.id for t in self.request.user.get_active_regions()]
                qs = qs.filter(Q(id__in=ids) | Q(region_id__in=ids))

            elif gconfig.limit_change_by_region_only(CandidatesList):
                ids = [t.id for t in self.request.user.get_active_regions()]
                qs = qs.filter(id__in=ids)

            elif gconfig.limit_change_by_district(CandidatesList):
                ids = [t.id for t in self.request.user.get_active_districts()]
                qs = qs.filter(id__in=ids)

        return qs


class TeamMembershipRoleAutocomplete(
    AutocompleteCheckMixin, autocomplete.Select2ListView
):
    def get_list(self):
        team_id = self.forwarded.get("team", None)
        if team_id:
            team = Team.objects.get(id=team_id)
            return team.available_roles_choices
        return []


class TeamSubtypesAutocomplete(AutocompleteCheckMixin, autocomplete.Select2ListView):
    def get_list(self):
        team_id = self.forwarded.get("parent", None)
        if team_id:
            team = Team.objects.get(id=team_id)
            return [(ch.value, ch.label) for ch in team.type_config.subtypes]
        return []


class GroupAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Group.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs


class GroupConfigAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = GroupConfig.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs.order_by("name")
