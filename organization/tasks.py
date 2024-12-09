from celery import shared_task
from celery.utils.log import get_task_logger

from .derived_groups import (
    clean_derived_groups_memberships,
    create_derived_groups,
    create_derived_groups_memberships,
)
from .models import Group, GroupConfig, TeamMembership

logger = get_task_logger(__name__)


@shared_task
def refresh_groups():
    """
    Aktualizuje automaticky generované skupiny a členství ve skupinách.
    """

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
        for group, created in create_derived_groups(tm, group_configs):
            if created:
                logger.info(f"Created new group: {group.name}")
                new_groups.append(group)

    # update existing groups
    groups = (
        Group.objects.filter(management=Group.Management.AUTO)
        .exclude(config=None)
        .select_related("config", "team")
    )

    # update names
    for group in groups:
        group.update_name()

    # update memberships
    for tm in TeamMembership.objects.all():
        clean_derived_groups_memberships(tm)
        create_derived_groups_memberships(tm, groups)

    return {"new_groups": [g.name for g in new_groups]}
