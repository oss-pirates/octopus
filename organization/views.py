from dal import autocomplete
from django.utils.html import format_html

from .models import Group, Team


class TeamWithParentAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Team.objects.all().select_related("parent__parent")
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs

    def get_result_label(self, item):
        if item.parent:
            if item.parent.parent and item.parent.type not in [Team.KS, Team.CEN]:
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
        return qs.live().filter(type__in=[Team.KS, Team.MS])


class TeamMembershipRoleAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        team_id = self.forwarded.get("team", None)
        if team_id:
            team = Team.objects.get(id=team_id)
            return team.available_roles.items()
        return []


class TeamSubtypesAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        team_id = self.forwarded.get("parent", None)
        if team_id:
            team = Team.objects.get(id=team_id)
            return [
                ch for ch in Team.TYPE_CHOICES if ch[0] in team.type_config.subtypes
            ]
        return []


class GroupAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Group.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs
