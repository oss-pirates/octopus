import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import Group
from pirates.signals import post_login

from sync.forumdb import ForumDB
from sync.keycloakapi import KeycloakAPI
from sync.keycloakdb import KeycloakDB
from sync.ldapdb import LdapDB
from sync.process import import_person

from .config import GROUPS, MembershipCondition

logger = logging.getLogger()


def import_new_person(sender, user, **kwargs):
    """
    Importuje Person pro nově přihlášeného uživatele.
    """
    if not user.person:
        keydb = KeycloakDB()
        keyapi = KeycloakAPI()
        forum = ForumDB()
        ldapdb = LdapDB()
        person = import_person(keydb, keyapi, forum, ldapdb, user.sso_id)
        if person:
            user.person = person
            user.save()
        else:
            logger.warning("Import new person failed for SSO ID: %s", user.sso_id)


def set_user_groups(sender, user, **kwargs):
    """
    Na základě členství v týmech související osoby nastavuje nebo maže uživateli
    is_staff flag, dostupné skupiny a případně aktivní skupinu.
    """
    if not user.person:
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
            # s shortcut=ANY definovaných v GroupConfig.bound_roles. Proto jim
            # nastavíme fejkový shortcut.
            shortcut=m["team__shortcut"] or "__no_shortcut__",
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
        if "request" in kwargs:
            messages.warning(
                kwargs["request"],
                "Nejste členem orgánu či týmu s přístupem do Chobotnice. Pokud si myslíte, že se jedná o omyl, kontaktujte AO.",
            )

    # aktualizujeme flag is_staff
    if available_groups and not user.is_staff:
        user.is_staff = True
        user.save()

    if not available_groups and user.is_staff:
        user.is_staff = False
        user.save()

    if not user.person.has_nda and user.is_staff:
        user.is_staff = False
        user.save()
        if "request" in kwargs:
            messages.warning(
                kwargs["request"],
                "Nemáme u vás evidováno, že máte NDA. Pokud si myslíte, že se jedná o omyl, kontaktujte AO.",
            )


post_login.connect(import_new_person)

if settings.PROJECT_NAME == "pj_octopus":
    post_login.connect(set_user_groups)
