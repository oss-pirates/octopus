from .models import Group, GroupMembership, Team


def create_derived_groups(team_membership, group_configs):
    result = []
    condition = team_membership.membership_condition()

    for group_config in group_configs:
        # if group has conditional roles for creating, we don't create it
        # when just bound roles match
        if group_config.precondition_roles:
            group_roles = group_config.precondition_roles
            is_precondition = True
        else:
            group_roles = group_config.bound_roles
            is_precondition = False

        for group_role in group_roles:
            if condition == group_role:
                if group_config.team:
                    teams = [group_config.team]
                elif group_config.is_shallow:
                    if team_membership.team.type == group_config.team_type:
                        teams = [team_membership.team]
                    else:
                        teams = []
                else:
                    teams = team_membership.team.ancestors(include_self=True).filter(
                        type=group_config.team_type
                    )

                # this may be necessary for precondition_roles
                if is_precondition and not teams:
                    teams = [
                        Team.objects.get(
                            parent_id=team_membership.team.parent_id,
                            type=group_config.team_type,
                        )
                    ]

                for team in teams:
                    group, created = Group.get_or_create(group_config, team)
                    result.append((group, created))

    return result


def create_derived_groups_memberships(team_membership, groups):
    if not team_membership.is_active():
        return

    condition = team_membership.membership_condition()

    for group in groups:
        group_config = group.config

        if group_config.is_shallow:
            if team_membership.team_id != group.team_id:
                continue
        else:
            if team_membership.team_id not in group.team_and_descendants_ids():
                continue

        for group_role in group_config.bound_roles:
            if condition == group_role:
                GroupMembership.objects.only("id").get_or_create(
                    person_id=team_membership.person_id,
                    group_id=group.id,
                    is_auto=True,
                    defaults={"team_membership_id": team_membership.id},
                )


def clean_derived_groups_memberships(team_membership):
    if team_membership.is_active():
        # delete group memberships which doesn't match condition anymore
        condition = team_membership.membership_condition()
        for gm in team_membership.groupmembership_set.all().select_related("group"):
            for group_role in gm.group.config.bound_roles:
                if condition == group_role:
                    break
            else:
                gm.delete()
    else:
        # for inactive group membership clean all
        for gm in team_membership.groupmembership_set.all():
            gm.delete()
