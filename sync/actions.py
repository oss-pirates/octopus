import random

from django.conf import settings
from django.utils.html import format_html

from emails.models import EmailAccount
from people.models import Person, PersonActionLog, PersonEvent
from sync.process import (
    deactivate_user_in_other_systems,
    reactivate_user_in_other_systems,
    update_username_in_other_systems,
)
from sync.tasks import (
    deactivate_zulip_user,
    delete_forum_user,
    delete_keycloak_user,
    delete_nalodeni_user,
)

from .connections import forum_db


def pre_anonymize_and_delete_checks(person):
    status_block = person.status not in [Person.Status.PERSON, Person.Status.DEAD]

    is_candidate = person.is_candidate

    has_applications = (
        person.verificationapplication_set.exists()
        or person.supporterapplication_set.exists()
        or person.membershipapplication_set.exists()
    )

    maybe_supporter = person.personevent_set.filter(
        event=PersonEvent.Event.SUPPORTER_BEGIN
    ).exists()

    maybe_member = person.personevent_set.filter(
        event=PersonEvent.Event.MEMBERSHIP_BEGIN
    ).exists()

    forum_block = False
    forum_value = "-"
    if person.forum_id:
        posts_count = forum_db.select_posts_count(person.forum_id)
        if posts_count > 0:
            forum_block = True
        forum_value = format_html(
            '<a href="{}" target="_blank">{} příspěvků</a>',
            settings.FORUM_POSTS_URL.format(person.forum_id),
            posts_count,
        )

    return [
        {
            "key": "status",
            "label": "status",
            "value": person.colored_status(),
            "anonymize": not status_block,
            "delete": not status_block,
        },
        {
            "key": "candidate",
            "label": "kandidát",
            "value": "ano" if is_candidate else "ne",
            "anonymize": not is_candidate,
            "delete": not is_candidate,
        },
        {
            "key": "applications",
            "label": "žádosti",
            "value": "ano" if has_applications else "ne",
            "anonymize": True,
            "delete": not has_applications,
        },
        {
            "key": "supporter",
            "label": "RegP (bývalý)",
            "value": "ano" if maybe_supporter else "ne",
            "anonymize": True,
            "delete": not maybe_supporter,
        },
        {
            "key": "member",
            "label": "člen (bývalý)",
            "value": "ano" if maybe_member else "ne",
            "anonymize": True,
            "delete": not maybe_member,
        },
        {
            "key": "forum_posts",
            "label": "fórum",
            "value": forum_value,
            "anonymize": True,
            "delete": not forum_block,
        },
    ]


def get_anonymous_username():
    for _ in range(100):
        num = random.randint(100, 99999)
        username = f"anonym{num}"
        if not Person.objects.filter(username_clean=username).exists():
            return username
    raise RuntimeError("Could not get free anonymous username in 100 tries.")


def change_username(person, new_username, user, change_reason=None):
    log = PersonActionLog(
        action=PersonActionLog.Action.CHANGE_USERNAME,
        user=user,
        person=person,
        username=new_username,
        note=change_reason,
    )
    log.copy_person_info(person)
    log.previous_username = person.username

    person.username = new_username
    person._change_reason = change_reason or ""
    person._history_user = user
    person.save()

    log.save()

    update_username_in_other_systems(person)


def anonymize_person(person, user, change_reason=None):
    new_username = get_anonymous_username()
    log = PersonActionLog(
        action=PersonActionLog.Action.ANONYMIZE,
        user=user,
        person=person,
        username=new_username,
        note=change_reason,
    )
    log.copy_person_info(person)
    log.previous_username = person.username

    person.applying_first_time = None
    person.birth_date = None
    person.can_be_contacted = False
    person.citizenship = None
    person.contact_address_city = None
    person.contact_address_is_same = None
    person.contact_address_name = None
    person.contact_address_street = None
    person.contact_address_visibility = Person.Visibility.SHOW_TO_ADMINISTRATION
    person.contact_address_zip = None
    person.contact_by_koks = False
    person.contact_email = None
    person.contact_email_visibility = Person.Visibility.SHOW_TO_ADMINISTRATION
    person.contact_for_donations = False
    person.criminal_record = None
    person.databox_id = None
    person.databox_id_visibility = Person.Visibility.SHOW_TO_ADMINISTRATION
    person.degree_after_name = None
    person.degree_before_name = None
    person.display_first_name = None
    person.display_last_name = None
    person.gender = None
    person.home_team = None
    person.interest_tags.clear()
    person.is_active = False
    person.is_display_name_approved = False
    person.is_verified = False
    person.nalodeni_tags.clear()
    person.occupation = None
    person.official_first_name = None
    person.official_last_name = None
    person.official_sex = None
    person.past_political_membership = None
    person.permanent_address_city = None
    person.permanent_address_name = None
    person.permanent_address_street = None
    person.permanent_address_zip = None
    person.phone = None
    person.phone_visibility = Person.Visibility.SHOW_TO_ADMINISTRATION
    person.skill_tags.clear()
    person.sms_for_cf = False
    person.sms_info = False
    person.sms_voting = False
    person.username = new_username

    person._change_reason = change_reason or ""
    person._history_user = user
    person.save()

    log.save()

    update_username_in_other_systems(person)
    deactivate_user_in_other_systems(person)
    # TODO anonymize in other systems
    # TODO first name last name Keycloak
    # TODO user info Forum


def delete_person(person, user, change_reason=None):
    log = PersonActionLog(
        action=PersonActionLog.Action.DELETE,
        user=user,
        username=person.username,
        note=change_reason,
    )
    log.copy_person_info(person)

    keycloak_id = person.keycloak_id
    forum_id = person.forum_id
    nalodeni_id = person.nalodeni_db_id
    zulip_id = person.zulip_id

    for ea in EmailAccount.objects.filter(person=person, is_internal=True):
        ea.delete()

    person.delete()

    log.save()

    if keycloak_id:
        delete_keycloak_user.delay(keycloak_id)
    if forum_id:
        delete_forum_user.delay(forum_id)
    if nalodeni_id:
        delete_nalodeni_user.delay(nalodeni_id)
    if zulip_id:
        deactivate_zulip_user.delay(zulip_id)
    # TODO other systems


def deactivate_person(person, user, change_reason=None):
    log = PersonActionLog(
        action=PersonActionLog.Action.DEACTIVATE,
        user=user,
        person=person,
        username=person.username,
        note=change_reason,
    )
    log.copy_person_info(person)

    person.is_active = False
    person._change_reason = change_reason or ""
    person._history_user = user
    person.save()

    log.save()

    deactivate_user_in_other_systems(person)


def reactivate_person(person, user, change_reason=None):
    log = PersonActionLog(
        action=PersonActionLog.Action.REACTIVATE,
        user=user,
        person=person,
        username=person.username,
        note=change_reason,
    )
    log.copy_person_info(person)

    person.is_active = True
    person._change_reason = change_reason or ""
    person._history_user = user
    person.save()

    log.save()

    reactivate_user_in_other_systems(person)
