import math
import time

from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from redminelib.exceptions import ResourceNotFoundError

from organization.models import Group
from people.models import Person

from .connections import (
    codimd_db,
    forum_db,
    keycloak_api,
    keycloak_db,
    mailtrain_api,
    mailtrain_db,
    nalodeni_db,
    nextcloud_db,
    redmine_api,
    redmine_db,
    zulip_api,
)
from .mailtrain import get_managed_namespaces, get_person_namespaces
from .process import (
    clean_new_memebrs_group,
    sync_group_members_from_forum,
    sync_group_members_to_keycloak,
    sync_group_members_to_nextcloud,
    sync_group_to_forum,
    sync_groups_from_forum,
    sync_groups_to_keycloak,
    sync_groups_to_nextcloud,
)
from .redmine import (
    activate_members_and_supporters_in_redmine,
    create_groups_in_redmine,
    sync_group_members_to_redmine,
    sync_group_names_to_redmine,
    sync_user_ids_from_redmine,
)

logger = get_task_logger(__name__)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def refresh_mailtrain_shares(person_id, extra_managed_namespaces=None):
    """
    Aktualizuje sdílení newsletterů apod. v Mailtrainu.
    """
    added, removed = [], []
    some_unmanaged = False
    created_in_mailtrain = False

    person = Person.objects.get(id=person_id)
    person_namespaces = get_person_namespaces(person)

    if person.mailtrain_id:
        user = mailtrain_db.select_user_by_id(person.mailtrain_id)
    else:
        user = mailtrain_db.select_user_by_username(person.username_clean)

        if not user:
            mailtrain_db.insert_users(
                person.username_clean, person.registration_email, person.display_name
            )
            user = mailtrain_db.select_user_by_username(person.username_clean)
            created_in_mailtrain = True

            if mailtrain_db.dry_run:
                return {"skiped": "Can't create users in dry run."}

        person.mailtrain_id = user.id
        person.save(update_fields=["mailtrain_id"])

    user_namespaces = mailtrain_db.select_user_namespaces(user.id)
    managed_namespaces = get_managed_namespaces()
    if extra_managed_namespaces:
        managed_namespaces.update(extra_managed_namespaces)

    # remove extra namespaces
    for namespace_id in user_namespaces - person_namespaces:
        if namespace_id not in managed_namespaces:
            some_unmanaged = True
            continue
        mailtrain_db.delete_shares_namespace(user.id, namespace_id)
        removed.append(namespace_id)

    # add missing namespaces
    for namespace_id in person_namespaces - user_namespaces:
        mailtrain_db.insert_shares_namespace(user.id, namespace_id)
        added.append(namespace_id)

    # setup other required shares etc.
    if added:
        if user.role == mailtrain_db.USER_ROLE_NOBODY:
            mailtrain_db.update_user_role(
                user.id, mailtrain_db.USER_ROLE_CAMPAIGNS_ADMIN
            )
        if not mailtrain_db.select_shares_mosaico_templates(user.id):
            mailtrain_db.insert_shares_mosaico_template(user.id)
        if not mailtrain_db.select_shares_send_configuration(user.id):
            mailtrain_db.insert_shares_send_configuration(user.id)

    # clean other required shares etc. when not necessary
    if not person_namespaces and not some_unmanaged:
        if user.role == mailtrain_db.USER_ROLE_CAMPAIGNS_ADMIN:
            mailtrain_db.update_user_role(user.id, mailtrain_db.USER_ROLE_NOBODY)
            mailtrain_db.delete_shares_mosaico_template(user.id)
            mailtrain_db.delete_shares_send_configuration(user.id)

    # refresh permissions in Mailtrain
    mailtrain_api.rebuild_permissions()

    return {
        "person": person.username,
        "added_namespaced": added,
        "removed_namespaces": removed,
        "person_namespaces": list(person_namespaces),
        "created_in_mailtrain": created_in_mailtrain,
    }


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_username_in_keycloak(keycloak_id, username):
    keycloak_api.update_username(keycloak_id, username)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_username_in_forum(forum_id, username):
    forum_db.update_username(forum_id, username)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_username_in_mailtrain(mailtrain_id, username):
    mailtrain_db.update_username(mailtrain_id, username)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_username_in_codimd(codimd_id, username):
    codimd_db.update_username(codimd_id, username)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_username_in_redmine(redmine_id, username):
    redmine_api.update_username(redmine_id, username)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def subscribe_newsletter(person_id, mailtrain_list_id, require_confirmation):
    person = Person.objects.get(id=person_id)
    mailtrain_api.subscribe(
        mailtrain_list_id,
        person.registration_email,
        person.first_name,
        person.last_name,
        require_confirmation=require_confirmation,
    )


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def verify_email_in_keycloak(person_id):
    person = Person.objects.get(id=person_id)
    user = keycloak_api.select_user_by_email(person.registration_email)
    if user:
        keycloak_api.update_email_verified(user.id)
    else:
        logger.warning(
            "Email in Keycloak changed before verification.",
            extra={
                "person": str(person),
                "person_registration_email": person.registration_email,
            },
        )


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def create_forum_user(person_id):
    person = Person.objects.get(id=person_id)
    if person.forum_id:
        logger.warning("Forum user already exists.", extra={"person": str(person)})
    else:
        now = math.floor(time.time())
        forum_user = forum_db.create_user(
            person.username, person.registration_email, now, person.keycloak_id
        )
        person.forum_id = forum_user.user_id
        person.save(update_fields=["forum_id"])

        if person.keycloak_id:
            update_forum_id_in_keycloak.delay(person.keycloak_id, person.forum_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def update_forum_id_in_keycloak(keycloak_id, forum_id):
    keycloak_api.update_attributes(keycloak_id, {"forum_id": forum_id})


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def delete_forum_user(forum_id):
    forum_db.delete_user(forum_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def delete_keycloak_user(keycloak_id):
    keycloak_api.delete_user(keycloak_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def deactivate_keycloak_user(keycloak_id):
    keycloak_api.deactivate_user(keycloak_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def reactivate_keycloak_user(keycloak_id):
    keycloak_api.activate_user(keycloak_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def delete_nalodeni_user(nalodeni_id):
    nalodeni_db.delete_user(nalodeni_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def deactivate_zulip_user(zulip_id):
    zulip_api.deactivate_user(zulip_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def reactivate_zulip_user(zulip_id):
    zulip_api.reactivate_user(zulip_id)


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def deactivate_redmine_user(redmine_id):
    try:
        redmine_api.deactivate_user(redmine_id)
    except ResourceNotFoundError:
        logger.warning(
            "Tried to deactivate Redmine user ID %s which does not exists.", redmine_id
        )


@shared_task(autoretry_for=(Exception,), max_retries=None, retry_backoff=True)
def reactivate_redmine_user(redmine_id):
    redmine_api.activate_user(redmine_id)


@shared_task
def sync_groups_forum():
    dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    logger.info("Sync skupin z fóra do Chobotnice...")
    sync_groups_from_forum(forum_db, dry_run=dry_run, printer=logger.info)

    logger.info("Sync členů skupin z fóra do Chobotnice...")
    sync_group_members_from_forum(forum_db, dry_run=dry_run, printer=logger.info)

    logger.info("Sync členů skupin do fóra...")
    for group in Group.objects.filter(sync_to_forum=True).exclude(forum_id=None):
        sync_group_to_forum(forum_db, group, dry_run=dry_run, printer=logger.info)
    clean_new_memebrs_group(forum_db, dry_run=dry_run, printer=logger.info)


@shared_task
def sync_groups_nextcloud():
    dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    logger.info("Sync skupin do Nextcloud...")
    sync_groups_to_nextcloud(nextcloud_db, dry_run=dry_run, printer=logger.info)
    sync_group_members_to_nextcloud(nextcloud_db, dry_run=dry_run, printer=logger.info)


@shared_task
def sync_groups_keycloak():
    dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    logger.info("Sync skupin do Keycloak...")
    sync_groups_to_keycloak(
        keycloak_db, keycloak_api, dry_run=dry_run, printer=logger.info
    )
    sync_group_members_to_keycloak(
        keycloak_db, keycloak_api, dry_run=dry_run, printer=logger.info
    )


@shared_task
def sync_users_redmine():
    dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    logger.info("Sync ID nových uživatelů z Redmine...")
    sync_user_ids_from_redmine(redmine_db, dry_run=dry_run, printer=logger.info)

    logger.info("Aktivace členů a RegP...")
    activate_members_and_supporters_in_redmine(
        redmine_db, redmine_api, dry_run=dry_run, printer=logger.info
    )


@shared_task
def sync_groups_redmine():
    dry_run = not settings.ALLOW_CHANGES_IN_REMOTE_SYSTEMS

    logger.info("Vytvoření nových skupin v Redmine...")
    create_groups_in_redmine(redmine_api, dry_run=dry_run, printer=logger.info)

    logger.info("Sync názvů skupin do Redmine...")
    sync_group_names_to_redmine(
        redmine_db, redmine_api, dry_run=dry_run, printer=logger.info
    )

    logger.info("Sync členů skupin do Redmine...")
    sync_group_members_to_redmine(
        redmine_db, redmine_api, dry_run=dry_run, printer=logger.info
    )
