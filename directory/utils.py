from organization.models import Team, TeamMembership
from people.models import Person


class VisibilityMixin:
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["visibility_choices"] = Person.Visibility

        if self.request.user.is_anonymous:
            context["visibility"] = Person.Visibility.SHOW_TO_ANYONE
            return context

        viewer = self.request.user.person

        # for person detail setup administration level visibility based of
        # viewer team membership
        if isinstance(self.object, Person):
            # central teams with all levels visibility
            if (
                viewer.teammembership_set.active()
                .filter(
                    team__shortcut__in=[
                        "AO",
                        "AT",
                        "chair",
                        "KK",
                        "KP",
                        "KT",
                        "KaS",
                        "OM",
                        "PO",
                        "RK",
                        "RP",
                        "TO",
                    ]
                )
                .exists()
            ):
                context["visibility"] = Person.Visibility.SHOW_TO_ADMINISTRATION
                return context

            person = self.object

            # team specific check before POS and KoKS because viewer may be
            # admin of some root level team
            team_ids = (
                viewer.teammembership_set.active()
                .filter(
                    role__in=[
                        TeamMembership.Role.HEAD,
                        TeamMembership.Role.DEPUTY_1,
                        TeamMembership.Role.ASSISTANT,
                    ]
                )
                .values_list("team_id", flat=True)
            )

            if person.teammembership_set.active().filter(team_id__in=team_ids).exists():
                context["visibility"] = Person.Visibility.SHOW_TO_ADMINISTRATION
                return context

            # region level for PKS and KoKS
            region_ids = (
                viewer.teammembership_set.active()
                .filter(team__type__in=[Team.Type.PKS, Team.Type.KOKS])
                .values_list("team__region_id", flat=True)
            )
            if person.teammembership_set.active().filter(
                team__region_id__in=region_ids
            ):
                context["visibility"] = Person.Visibility.SHOW_TO_ADMINISTRATION
                return context

            # district level for PMS
            district_ids = (
                viewer.teammembership_set.active()
                .filter(team__type=Team.Type.PMS)
                .values_list("team__district_id", flat=True)
            )
            if person.teammembership_set.active().filter(
                team__district_id__in=district_ids
            ):
                context["visibility"] = Person.Visibility.SHOW_TO_ADMINISTRATION
                return context

        if viewer.is_member_like:
            context["visibility"] = Person.Visibility.SHOW_TO_MEMBERS
        elif viewer.is_supporter_like:
            context["visibility"] = Person.Visibility.SHOW_TO_SUPPORTERS
        else:
            context["visibility"] = Person.Visibility.SHOW_TO_LOGGED_IN

        return context
