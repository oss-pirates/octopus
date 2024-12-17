from dal import autocomplete
from django.contrib.postgres.lookups import Unaccent
from django.db.models import Count, Q
from django.utils.html import format_html

from elections.models import CandidatesList
from octopus.utils import AutocompleteCheckMixin
from users.utils import get_user_admined_team_ids, is_team_admin

from .models import Group, GroupConfig, Team
from .utils import team_members_count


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


class TeamWithParentAdminedAutocomplete(TeamWithParentAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        if is_team_admin(self.request.user):
            qs = qs.filter(id__in=get_user_admined_team_ids(self.request.user))
        return qs


class TeamHasEditableMembersAutocomplete(TeamWithParentAdminedAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        qs = [t for t in qs if t.has_editable_members]
        if is_team_admin(self.request.user):
            qs = [t for t in qs if not t.type_config.restricted_edit]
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


class TeamForMessagingAutocomplete(TeamWithParentAdminedAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        qs = qs.live()

        gconfig = self.request.user.get_active_group_config()

        if gconfig.limit_messaging_by_region(Team):
            ids = [t.id for t in self.request.user.get_active_regions()]
            qs = qs.filter(Q(id__in=ids) | Q(region_id__in=ids))

        elif gconfig.limit_messaging_by_region_only(Team):
            ids = [t.id for t in self.request.user.get_active_regions()]
            qs = qs.filter(id__in=ids)

        elif gconfig.limit_messaging_by_district(Team):
            ids = [t.id for t in self.request.user.get_active_districts()]
            qs = qs.filter(id__in=ids)

        qs = qs.annotate(members_count=team_members_count())

        qs = [t for t in qs if t.available_roles]
        return qs

    def get_result_label(self, item):
        label = super().get_result_label(item)

        if item.members_count == 1:
            people_label = "osoba"
        elif item.members_count <= 4:
            people_label = "osoby"
        else:
            people_label = "osob"

        return format_html(
            '{} &nbsp;&nbsp; <span class="text-quiet">({} {})</span>',
            label,
            item.members_count,
            people_label,
        )

    def get_selected_result_label(self, item):
        return str(item)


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


class GroupForMessagingAutocomplete(GroupAutocomplete):
    def get_queryset(self):
        qs = super().get_queryset()
        qs = qs.annotate(members_count=Count("membership", distinct=True)).filter(
            members_count__gt=0
        )

        gconfig = self.request.user.get_active_group_config()

        if gconfig.limit_messaging_by_region(Team):
            ids = [t.id for t in self.request.user.get_active_regions()]
            qs = qs.filter(Q(team__id__in=ids) | Q(team__region_id__in=ids))

        elif gconfig.limit_messaging_by_region_only(Team):
            ids = [t.id for t in self.request.user.get_active_regions()]
            qs = qs.filter(team__id__in=ids)

        elif gconfig.limit_messaging_by_district(Team):
            ids = [t.id for t in self.request.user.get_active_districts()]
            qs = qs.filter(team__id__in=ids)

        qs = qs.order_by(Unaccent("name"))
        return qs

    def get_result_label(self, item):
        label = super().get_result_label(item)

        if item.members_count == 1:
            people_label = "osoba"
        elif item.members_count <= 4:
            people_label = "osoby"
        else:
            people_label = "osob"

        return format_html(
            '{} &nbsp;&nbsp; <span class="text-quiet">({} {})</span>',
            label,
            item.members_count,
            people_label,
        )

    def get_selected_result_label(self, item):
        return str(item)


class GroupConfigAutocomplete(autocomplete.Select2QuerySetView):
    def get_queryset(self):
        qs = GroupConfig.objects.all()
        if self.q:
            qs = qs.filter(name__icontains=self.q)
        return qs.order_by("name")
