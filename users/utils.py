import logging

from django.contrib import messages
from django.contrib.auth.models import Group as AuthGroup
from django.db.models import Q

from organization.models import Team

from .config import (
    ADMIN_TEAM_ROLES_CLUB,
    ADMIN_TEAM_ROLES_TEAM,
    ADMIN_TEAM_TYPES_CLUB,
    ADMIN_TEAM_TYPES_TEAM,
    AUTH_GROUPS,
    GROUP_NAME_ADMIN_TEAM,
    GROUP_NAME_KOKS,
    GROUP_NAME_PKS,
    GROUP_NAME_PMS,
    MembershipCondition,
)

logger = logging.getLogger()


def reset_user_auth_groups(user, request=None):
    """
    Na základě členství v týmech související osoby nastavuje nebo maže uživateli
    is_staff flag, dostupné skupiny a případně aktivní skupinu.
    """
    if not user.person:
        if request:
            logger.warning(
                "User without related Person tried to login. SSO ID: %s", user.sso_id
            )
        if user.is_staff:
            user.is_staff = False
            user.save()
        return

    # z týmů do kterých uživatel patří vygenerujeme podmínky členství
    memberships = user.person.teammembership_set.active().values(
        "role", "team__type", "team__shortcut"
    )
    roles = {
        MembershipCondition(
            role=m["role"],
            type=m["team__type"],
            # Týmy bez shortcut dělají bordel při porovnání s MembershipCondition
            # s shortcut=ANY definovaných v AuthGroupConfig.bound_roles. Proto jim
            # nastavíme fejkový shortcut.
            shortcut=m["team__shortcut"] or "__no_shortcut__",
        )
        for m in memberships
    }

    # zjistíme, které skupiny má mít uživatel přiřazeny
    missing_nda = False
    available_groups_configs = []
    for group in AUTH_GROUPS.values():
        # kvůli speciální __eq__ metodě nelze použít průnik množin :-(
        for group_role in group.bound_roles:
            for role in roles:
                if role == group_role:
                    if group.requires_nda and not user.person.has_nda:
                        missing_nda = True
                        if request:
                            msg = f"Vaše role „{group.name}“ vyžaduje NDA. Nemáme u vás evidováno, že máte NDA. Pokud si myslíte, že se jedná o omyl, kontaktujte AO."
                            messages.warning(request, msg)
                    else:
                        available_groups_configs.append(group)
                    break

    # aktualizujeme dostupné skupiny uživatele (nebo je smažeme)
    names = {g.name for g in available_groups_configs}
    available_groups = list(AuthGroup.objects.filter(name__in=names))
    user.available_groups.set(available_groups)

    # aktualizujeme aktivní skupinu (nebo ji smažeme)
    if available_groups:
        # měla by být jen jedna, ale kdyby do toho někdo hrabal, tak pro jistotu
        # nastavíme na jednu
        active_group = user.get_active_group()
        if active_group not in available_groups:
            active_group = available_groups[0]
        user.set_active_group(active_group)
    else:
        user.groups.clear()

        if not missing_nda and request:
            msg = "Nejste členem orgánu či týmu s přístupem do Chobotnice. Pokud si myslíte, že se jedná o omyl, kontaktujte AO."
            messages.warning(request, msg)

    # aktualizujeme flag is_staff
    if available_groups and not user.is_staff:
        user.is_staff = True
        user.save()

    if not available_groups and user.is_staff:
        user.is_staff = False
        user.save()


def is_team_admin(user):
    group = user.get_active_group()

    if not group:
        return False

    if group.name in [
        GROUP_NAME_ADMIN_TEAM,
        GROUP_NAME_KOKS,
        GROUP_NAME_PKS,
        GROUP_NAME_PMS,
    ]:
        return True

    return False


def get_user_admined_team_ids(user):
    group = user.get_active_group()

    ids = set()

    if group.name == GROUP_NAME_ADMIN_TEAM:
        tm_ids = set(
            user.person.teammembership_set.active()
            .filter(
                Q(
                    team__type__in=ADMIN_TEAM_TYPES_TEAM,
                    role__in=ADMIN_TEAM_ROLES_TEAM,
                )
                | Q(
                    team__type__in=ADMIN_TEAM_TYPES_CLUB,
                    role__in=ADMIN_TEAM_ROLES_CLUB,
                )
            )
            .values_list("team_id", flat=True)
        )

        for team in Team.objects.filter(id__in=tm_ids):
            ids |= set(
                team.descendants(include_self=True)
                .filter(type__in=ADMIN_TEAM_TYPES_TEAM + ADMIN_TEAM_TYPES_CLUB)
                .values_list("id", flat=True)
            )

        return ids

    if group.name == GROUP_NAME_PKS:
        tm_ids = set(
            user.person.teammembership_set.active()
            .filter(team__type=Team.Type.PKS)
            .values_list("team__region_id", flat=True)
        )

    elif group.name == GROUP_NAME_PMS:
        tm_ids = set(
            user.person.teammembership_set.active()
            .filter(team__type=Team.Type.PMS)
            .values_list("team__district_id", flat=True)
        )

    elif group.name == GROUP_NAME_KOKS:
        tm_ids = set(
            user.person.teammembership_set.active()
            .filter(team__type=Team.Type.KOKS)
            .values_list("team__region_id", flat=True)
        )

    for team in Team.objects.filter(id__in=tm_ids):
        ids |= set(team.descendants(include_self=True).values_list("id", flat=True))

    return ids


def is_this_team_admin(user, team):
    if not is_team_admin(user):
        return False

    return team.id in get_user_admined_team_ids(user)
