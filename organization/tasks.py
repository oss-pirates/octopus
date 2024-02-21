from celery import shared_task

from .models import Group, GroupConfig, TeamMembership


@shared_task
def refresh_groups():
    """
    Aktualizuje automaticky generované skupiny a členství ve skupinách.
    """

    # update existing groups
    for group in (
        Group.objects.filter(management=Group.Management.AUTO)
        .exclude(config=None)
        .select_related("config", "team", "team__region", "team__district")
    ):
        group.update_auto_memberships()
        group.update_name()

    # create new groups
    group_configs = GroupConfig.objects.all()
    new_groups = []

    tms = (
        TeamMembership.objects.active()
        .select_related("team")
        .order_by("team_id", "role", "is_suspended")
        .distinct("team_id", "role", "is_suspended")
    )
    for tm in tms:
        for group, created in tm.create_auto_groups(group_configs):
            if created:
                new_groups.append(group)

    return {"new_groups": [g.name for g in new_groups]}
