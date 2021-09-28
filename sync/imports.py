import logging
from datetime import datetime

from organization.models import Team
from people.models import Person, PersonEvent

logger = logging.getLogger()


def get_registration_info(forum_user, key_user):
    if forum_user.user_regdate > key_user.created_timestamp:
        reg_date = datetime.fromtimestamp(key_user.created_timestamp)
        note = "datum z databáze Keycloak"
    else:
        reg_date = datetime.fromtimestamp(forum_user.user_regdate)
        note = "datum z databáze fóra"
    return (reg_date, note)


def import_person(keycloak, forum, *, username=None, sso_id=None):
    """
    Vrací instanci Person, nebo None pokud import selže.
    """
    if username is None and sso_id is None:
        raise ValueError("Provide either username or sso_id.")

    # získání dat

    if username:
        key_user = keycloak.select_user_by_username(username)
        if key_user is None:
            logger.warning("Username '%s' not found in Keycloak.", username)
            return None
    else:
        key_user = keycloak.select_user_by_id(sso_id)
        if key_user is None:
            logger.warning("SSO ID '%s' not found in Keycloak.", sso_id)
            return None

    if username is None:
        username = key_user.username

    forum_user = forum.select_user_by_username(username)
    if forum_user is None:
        logger.warning("Username '%s' not found in Forum.", username)

        forum_id = keycloak.select_forum_id(key_user.id)
        if forum_id:
            forum_user = forum.select_user_by_id(forum_id)
        else:
            logger.warning("Forum ID not found in Keycloak for '%s'", username)
            return None

    # verifikace dat

    if not key_user.email_verified:
        logger.warning("Email not verified in Keycloak for username '%s'.", username)
        return None

    # získání home team dle skupin na fóru

    forum_group_ids = forum.select_user_groups(forum_user.user_id)
    team = Team.objects.filter(
        forum_id__in=forum_group_ids,
        type__in=[Team.KF, Team.MF, Team.KS_REGP, Team.MS_REGP],
    ).first()
    home_team = team.parent if team else None

    # uložení do DB

    person = Person()

    person.forum_id = forum_user.user_id
    person.username = forum_user.username
    person.registration_email = forum_user.user_email
    person.home_team = home_team

    person.keycloak_id = key_user.id
    if key_user.first_name != "Pirát":
        person.official_first_name = key_user.first_name
        person.official_last_name = key_user.last_name

    person.save()

    # zpracování eventů

    date_registered, note_registered = get_registration_info(forum_user, key_user)

    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.REGISTRATION,
        date=date_registered,
        note=note_registered,
        is_auto=False,
    )

    return person
