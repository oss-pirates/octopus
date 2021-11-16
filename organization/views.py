from dal import autocomplete
from django.utils.html import format_html

from .models import Team


class TeamWithParentAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = Team.objects.all().select_related("parent__parent")
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        qs = [t for t in qs if t.available_roles and not t.type_config.auto_members]
        return qs

    def get_result_label(self, item):
        if item.parent:
            if item.parent.parent:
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


class TeamMembershipRoleAutocomplete(autocomplete.Select2ListView):
    def get_list(self):
        team_id = self.forwarded.get("team", None)
        if team_id:
            team = Team.objects.get(id=team_id)
            return team.available_roles.items()
        return []
