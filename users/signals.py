import logging

from django.conf import settings
from pirates.signals import post_login

from sync.forumdb import ForumDB
from sync.keycloakapi import KeycloakAPI
from sync.keycloakdb import KeycloakDB
from sync.ldapdb import LdapDB
from sync.process import import_person

from .utils import reset_user_auth_groups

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


def _reset_user_auth_groups(sender, user, **kwargs):
    """
    Na základě členství v týmech související osoby nastavuje nebo maže uživateli
    is_staff flag, dostupné skupiny a případně aktivní skupinu.
    """
    reset_user_auth_groups(user, kwargs.get("request"))


post_login.connect(import_new_person)

if settings.PROJECT_NAME == "pj_octopus":
    post_login.connect(_reset_user_auth_groups)
