import logging

from django.contrib.auth.models import Group
from pirates.signals import post_login

from people.models import Person

from .config import GROUPS, MembershipCondition

logger = logging.getLogger()


def set_user_groups(sender, user, created, claims, **kwargs):
    """
    Na základě členství v týmech související osoby nastavuje nebo maže uživateli
    is_staff flag, dostupné skupiny a případně aktivní skupinu.
    """
    try:
        person = Person.objects.get(keycloak_id=claims["sub"])
    except Person.DoesNotExist:
        logger.warning("Missing Person with Keycloak ID '%s'.", claims["sub"])
        if user.is_staff:
            user.is_staff = False
            user.save()
        return

    # z týmů do kterých uživatel patří vygenerujeme podmínky členství
    memberships = person.teammembership_set.values(
        "role", "team__type", "team__shortcut"
    )
    roles = {
        MembershipCondition(
            role=m["role"], type=m["team__type"], shortcut=m["team__shortcut"]
        )
        for m in memberships
    }

    # zjistíme, které skupiny má mít uživatel přiřazeny
    available_groups_configs = []
    for group in GROUPS.values():
        # kvůli speciální __eq__ metodě nelze použít průnik množin :-(
        for group_role in group.bound_roles:
            for role in roles:
                if role == group_role:
                    available_groups_configs.append(group)
                    break

    # aktualizujeme dostupné skupiny uživatele (nebo je smažeme)
    names = {g.name for g in available_groups_configs}
    available_groups = list(Group.objects.filter(name__in=names))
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

    # aktualizujeme flag is_staff
    if available_groups and not user.is_staff:
        user.is_staff = True
        user.save()

    if not available_groups and user.is_staff:
        user.is_staff = False
        user.save()

    if not person.has_nda and user.is_staff:
        logger.warning("Person without NDA tried to log in. %s", person)
        user.is_staff = False
        user.save()


post_login.connect(set_user_groups)
