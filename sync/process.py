import logging
import math
import re
from datetime import datetime

from django.conf import settings
from django.db.models import Q
from django.db.models.functions import Coalesce
from unidecode import unidecode

from notifications.models import Notification
from onboarding.models import Registration
from organization.models import Group, GroupMembership, TeamMembership
from people.models import Person, PersonEvent

from .constants import FIX_USERNAME_EMAIL_BODY, FIX_USERNAME_EMAIL_SUBJECT
from .forumdb import DEFAULT_GROUP, NEW_MEMBERS_GROUP, exclude_forum_specific_groups
from .zulipapi import ZulipAPI

logger = logging.getLogger()


def is_email_banned(email):
    for ending in settings.BANNED_REGISTRATION_EMAILS:
        if email.endswith(ending):
            return True
    return False


def sync_registration_emails_from_keycloak(
    keydb, keyapi, *, dry_run=False, printer=print
):
    """
    Synchronizuje registrační emaily z Keycloak do Chobotnice
    """
    key_data = set(keydb.select_registration_emails())
    oct_data = set(Person.objects.values_list("keycloak_id", "registration_email"))
    diff = oct_data - key_data

    key_dict = dict(key_data)

    for keycloak_id, email in diff:
        new_email = key_dict.get(keycloak_id)

        if not new_email:
            continue

        if is_email_banned(new_email):
            printer(f" - banned email for {keycloak_id}: {new_email} -> {email}")
            if not dry_run:
                try:
                    keyapi.update_email(keycloak_id, email)
                except Exception as exc:
                    printer(f"  ^ change failed: {exc}")
                    logging.error(
                        "Banned email fix failed for %s", keycloak_id, exc_info=True
                    )
        else:
            if not dry_run:
                person = Person.objects.get(keycloak_id=keycloak_id)
                person.registration_email = new_email
                person._change_reason = "sync registračního emailu z Keycloaku"
                person.save()
            printer(f" + {keycloak_id}: {email} -> {new_email}")


def sync_registration_emails_to_forum(forum, *, dry_run=False, printer=print):
    """
    Synchronizuje registrační emaily z Chobotnice do fóra
    """
    oct_data = set(Person.objects.values_list("forum_id", "registration_email"))
    forum_data = set(forum.select_registration_emails())
    diff = forum_data - oct_data

    oct_dict = dict(oct_data)

    for forum_id, email in diff:
        new_email = oct_dict.get(forum_id)

        if not new_email:
            continue

        if not dry_run:
            forum.update_email(forum_id, new_email)

        printer(f" + {forum_id:5d}: {email} -> {new_email}")


def sync_names_to_keycloak(keyapi, keydb, *, dry_run=False, printer=print):
    """
    Synchronizuje jméno a příjmení z Chobotnice do Keycloaku
    """
    oct_data = set(
        Person.objects.annotate(
            first_name=Coalesce("display_first_name", "official_first_name"),
            last_name=Coalesce("display_last_name", "official_last_name"),
        )
        .filter(is_display_name_approved=True)
        .exclude(first_name=None)
        .exclude(last_name=None)
        .values_list("keycloak_id", "first_name", "last_name")
    )
    oct_data |= set(
        Person.objects.annotate()
        .filter(is_display_name_approved=False)
        .exclude(official_first_name=None)
        .exclude(official_last_name=None)
        .values_list("keycloak_id", "official_first_name", "official_last_name")
    )
    key_data = set(keydb.select_names())
    diff = key_data - oct_data

    oct_dict = {id: (first_name, last_name) for id, first_name, last_name in oct_data}

    for keycloak_id, old_first_name, old_last_name in diff:
        if keycloak_id not in oct_dict:
            continue

        first_name, last_name = oct_dict[keycloak_id]

        if not dry_run:
            keyapi.update_name(keycloak_id, first_name, last_name)

        printer(
            f" + {keycloak_id}: {old_first_name} {old_last_name} -> {first_name} {last_name}"
        )


def make_compatible_username(username, replacer="."):
    if re.match(r"^[a-zA-Z0-9._-]+$", username):
        return username
    username = unidecode(username)
    username = re.sub(r"((?![a-zA-Z0-9._-]).)", replacer, username)
    return username


def is_valid_username(username):
    return username == make_compatible_username(username)


def get_registration_info(forum_user, key_user):
    key_reg_timestamp = math.floor(key_user.created_timestamp / 1000)
    if not forum_user or forum_user.user_regdate >= key_reg_timestamp:
        reg_date = datetime.fromtimestamp(key_reg_timestamp)
        note = None
    else:
        reg_date = datetime.fromtimestamp(forum_user.user_regdate)
        note = "datum z databáze fóra"
    return (reg_date, note)


def import_person(keydb, keyapi, forum, keycloak_id):
    """
    Vrací instanci Person, nebo None pokud import selže.
    """
    # získání usera z Keycloaku

    key_user = keydb.select_user_by_id(keycloak_id)
    if key_user is None:
        logger.warning("SSO ID '%s' not found in Keycloak.", keycloak_id)
        return None

    username = key_user.username
    key_is_active = key_user.email_verified and key_user.enabled

    # získání nebo vytvoření usera ve fóru

    forum_user = forum.select_user_by_username(username)
    if forum_user is None:
        forum_id = keydb.select_forum_id(key_user.id)
        if forum_id:
            forum_user = forum.select_user_by_id(forum_id)
            logger.warning(
                "Wrong username in Forum '%s' for user '%s'",
                forum_user.username_clean,
                username,
            )
        else:
            if key_is_active:
                reg_date = math.floor(key_user.created_timestamp / 1000)
                forum_user = forum.create_user(
                    username, key_user.email, reg_date, keycloak_id
                )

    if key_is_active and forum_user.user_type == forum.UserType.DISABLED:
        logger.warning(
            "Deactivated user in Forum who should be active '%s'", forum_user.username
        )
        forum.update_user(forum_user.user_id, user_type=forum.UserType.ACTIVE.value)

    # vytvoření Person

    person = Person()
    person.keycloak_id = key_user.id
    person.registration_email = key_user.email
    person.official_first_name = key_user.first_name
    person.official_last_name = key_user.last_name
    if key_is_active:
        person.is_active = True
    if forum_user:
        person.forum_id = forum_user.user_id
        person.username = forum_user.username
    else:
        person.username = username
    person.save()

    # zpracování eventů

    date_registered, note_registered = get_registration_info(forum_user, key_user)

    PersonEvent.objects.create(
        person=person,
        event=PersonEvent.Event.REGISTRATION,
        date=date_registered,
        note=note_registered,
        is_auto=False,
    )

    if person.forum_id:
        keyapi.update_attributes(
            keycloak_id, {"octopus_id": person.id, "forum_id": person.forum_id}
        )
    else:
        keyapi.update_attributes(keycloak_id, {"octopus_id": person.id})

    return person


def make_zulip_email(person):
    return f"{person.keycloak_id}@zulip.pirati.cz"


def make_zulip_name(person):
    if person.is_verified:
        return person.display_name
    return f"{person.display_name} {settings.ZULIP_NOT_VERIFIED_MARK}"


def create_zulip_user(zapi, person):
    """
    Vytvoří uživatele v Zulipu
    """
    if person.zulip_id:
        raise ValueError(f"Person {person} has Zulip account.")

    email = make_zulip_email(person)
    name = make_zulip_name(person)
    zulip_id = zapi.create_user(email, name)

    if zapi.dry_run:
        return None

    person.zulip_id = zulip_id
    person.save_without_historical_record()

    if not (person.is_member_like or person.is_supporter_like):
        zapi.update_user(zulip_id, role=ZulipAPI.GUEST)

    if person.is_member_like:
        stream_names = zapi.get_stream_names(settings.ZULIP_DEFAULT_STREAMS_MEMBER)
        zapi.add_subscriptions(zulip_id, stream_names)

    if person.is_supporter_like:
        stream_names = zapi.get_stream_names(settings.ZULIP_DEFAULT_STREAMS_SUPPORTER)
        zapi.add_subscriptions(zulip_id, stream_names)

    return zulip_id


def username_gen(username):
    if "@" in username:
        m = re.match(r"(.+)@(.+)\.", username)
        prefix = m.group(1)
        suffix = m.group(2)
        yield prefix
        yield f"{prefix}.{suffix}"
    if " " in username:
        yield make_compatible_username(username)
        yield make_compatible_username(username, "_")


def is_username_available(username, keycloak_id, forum_id, keyapi, forum):
    key_user = keyapi.select_user_by_username(username)
    if key_user and key_user.id != keycloak_id:
        return False

    forum_user = forum.select_user_by_username(username)
    if forum_user and forum_user.user_id != forum_id:
        return False

    return True


def fix_wrong_usernames(keyapi, forum, *, dry_run=False, printer=print):
    for person in Person.objects.filter(
        Q(username__contains="@") | Q(username__contains=" ")
    ):
        printer(f" . fixing {person.keycloak_id} {person.username}")

        for username in username_gen(person.username):
            if is_username_available(
                username, person.keycloak_id, person.forum_id, keyapi, forum
            ):
                new_username = username
                printer(f"   + available: {username}")
                break
            else:
                printer(f"   - not avai.: {username}")
        else:
            printer("   . skipping not available usernames")
            continue

        body = FIX_USERNAME_EMAIL_BODY.format(person.username, new_username)
        if not dry_run:
            person.username = new_username
            person._change_reason = "auto fix username"
            person.save()
            keyapi.update_username(person.keycloak_id, new_username)
            forum.update_username(person.forum_id, new_username)

            email = Notification.objects.create(
                subject=FIX_USERNAME_EMAIL_SUBJECT,
                body=body,
                recipient=person.registration_email,
                person=person,
            )
            try:
                email.send()
            except:
                pass

            printer(f"   + changed username to {new_username}")


def refresh_user_chosen_group(forum, forum_user, default_group):
    """
    Nastaví výchozí skupinu uživatele a související hodnost a barvu dle priority
    skupin ve fóru.
    """
    forum_group_ids = set(forum.select_user_groups(forum_user.user_id))
    guest_group_ids = set(
        TeamMembership.objects.active()
        .filter(
            person__forum_id=forum_user.user_id, role=TeamMembership.Role.GUEST_MEMBER
        )
        .values_list("groupmembership__group__forum_id", flat=True)
    )
    group_ids = forum_group_ids - guest_group_ids
    groups = Group.objects.filter(forum_id__in=group_ids, sync_to_forum=True)

    if (
        forum_user.group_id == default_group.group_id
        or Group.objects.filter(
            sync_to_forum=True, forum_id=forum_user.group_id
        ).exists()
    ):
        if groups:
            groups = sorted(groups, key=lambda g: g.config.forum_priority)
            chosen_group = forum.select_group(groups[0].forum_id)
        else:
            chosen_group = default_group

        if (
            forum_user.group_id != chosen_group.group_id
            or forum_user.user_rank != chosen_group.group_rank
            or forum_user.user_colour != chosen_group.group_colour
        ):
            forum.update_user(
                forum_user.user_id,
                group_id=chosen_group.group_id,
                user_rank=chosen_group.group_rank,
                user_colour=chosen_group.group_colour,
            )


def sync_group_to_forum(forum, group, *, dry_run=False, printer=print):
    """
    Synchronizuje skupinu do fóra.
    """
    default_group = forum.select_group(DEFAULT_GROUP)
    forum_group = forum.select_group(group.forum_id)
    forum_members = set(forum.select_group_members(forum_group.group_id))
    members = set(group.memberships.values_list("person__forum_id", flat=True))

    if forum_group.group_name != group.name:
        printer(f"   + {forum_group.group_name} -> {group.name}")
        if not dry_run:
            forum.update_group(group.forum_id, group_name=group.name)

    # missing members
    for user_id in members - forum_members:
        forum_user = forum.select_user_by_id(user_id)
        printer(f"   + {group}: {user_id} {forum_user.username}")
        if not dry_run:
            forum.insert_user_group(user_id, forum_group.group_id)
            refresh_user_chosen_group(forum, forum_user, default_group)
            forum.clear_user_permissions_cache(user_id)

    # orphaned members
    for user_id in forum_members - members:
        forum_user = forum.select_user_by_id(user_id)
        printer(f"   - {group}: {user_id} {forum_user.username}")
        if not dry_run:
            forum.delete_user_group(user_id, forum_group.group_id)
            if forum_user.group_id == forum_group.group_id:
                forum.update_user(
                    forum_user.user_id,
                    group_id=default_group.group_id,
                    user_rank=default_group.group_rank,
                    user_colour=default_group.group_colour,
                )
                forum_user = forum.select_user_by_id(forum_user.user_id)
            refresh_user_chosen_group(forum, forum_user, default_group)
            forum.clear_user_permissions_cache(user_id)


def clean_new_memebrs_group(forum, *, dry_run=False, printer=print):
    """
    Zruší skupinu „Noví uživatelé fóra“ pro členy a RegP."
    """
    forum_members = set(forum.select_group_members(NEW_MEMBERS_GROUP))
    members_and_supporters = set(
        Person.objects.filter(
            status__in=[
                Person.Status.MEMBER,
                Person.Status.SUSPENDED_MEMBER,
                Person.Status.SUPPORTER,
                Person.Status.SUSPENDED_SUPPORTER,
            ]
        ).values_list("forum_id", flat=True)
    )

    for user_id in forum_members & members_and_supporters:
        printer(f"   - Noví členové fóra: {user_id}")
        if not dry_run:
            forum.delete_user_group(user_id, NEW_MEMBERS_GROUP)


def sync_groups_from_forum(forum, *, dry_run=False, printer=print):
    """
    Synchronizace skupin z fóra do Chobotnice
    """
    groups = exclude_forum_specific_groups(forum.select_all_groups())

    # exclude groups synced from octopus to forum
    synced_from_octopus_ids = Group.objects.filter(sync_to_forum=True).values_list(
        "forum_id", flat=True
    )
    groups = [g for g in groups if g.group_id not in synced_from_octopus_ids]
    groups.sort(key=lambda g: g.group_name)

    # identify new and changed groups
    existing_pairs = Group.objects.filter(
        management=Group.Management.FORUM
    ).values_list("forum_id", "name")
    existing_ids = {g[0] for g in existing_pairs}

    new_groups = []
    changed_groups = []
    for group in groups:
        if group.group_id in existing_ids:
            if (group.group_id, group.group_name) not in existing_pairs:
                changed_groups.append(group)
        else:
            new_groups.append(group)

    # update changed groups
    printer("\n. updating changed groups")
    for group in changed_groups:
        octopus_group = Group.objects.get(forum_id=group.group_id)
        printer(f"  + {octopus_group.name} -> {group.group_name}")
        if not dry_run:
            octopus_group.name = group.group_name
            octopus_group.save()

    # create new groups
    printer("\n. creating new groups")
    for group in new_groups:
        printer(f"  + {group.group_id:3d} | {group.group_name}")

        octo_group = Group.objects.filter(
            name__unaccent__iexact=group.group_name
        ).first()
        if octo_group:
            printer(f"    . found as: {octo_group.name}")
            if not dry_run:
                octo_group.forum_id = group.group_id
                octo_group.sync_to_forum = True
                octo_group.save()
            continue

        if group.group_name.startswith("RegP "):
            printer(f"    - skipping unexpected group: {group.group_name}")
            continue

        if not dry_run:
            Group.objects.create(
                management=Group.Management.FORUM,
                forum_id=group.group_id,
                name=group.group_name,
            )


def sync_group_members_from_forum(forum, *, dry_run=False, printer=print):
    """
    Synchronizace členů skupin z fóra do Chobotnice
    """
    group_ids = Group.objects.filter(management=Group.Management.FORUM).values_list(
        "forum_id", flat=True
    )

    memberships = set(
        GroupMembership.objects.filter(
            group__management=Group.Management.FORUM
        ).values_list("group__forum_id", "person__forum_id")
    )

    forum_memberships = forum.select_all_group_members()
    forum_memberships = {
        (m.group_id, m.user_id) for m in forum_memberships if m.group_id in group_ids
    }

    missing = forum_memberships - memberships
    orphaned = memberships - forum_memberships

    printer("\n. removing orphaned members...")
    for group_id, user_id in sorted(orphaned):
        gm = GroupMembership.objects.get(
            group__forum_id=group_id, person__forum_id=user_id
        )
        printer(f"  - {gm}")
        if not dry_run:
            gm.delete()

    printer("\n. adding missing members...")

    person_cache = {}
    group_cache = {}

    for group_id, user_id in sorted(missing):
        if group_id not in group_cache:
            group_cache[group_id] = Group.objects.get(forum_id=group_id)
        group = group_cache[group_id]

        if user_id not in person_cache:
            try:
                person_cache[user_id] = Person.objects.get(forum_id=user_id)
            except Person.DoesNotExist:
                printer(f"  - missing person with forum_id {user_id}")
                logger.warning("Missing person with forum_id '%s'.", user_id)
                continue
        person = person_cache[user_id]

        printer(f"  + {person} -> {group}")
        if not dry_run:
            GroupMembership.objects.create(group=group, person=person)


def sync_groups_to_nextcloud(nextcloud, *, dry_run=False, printer=print):
    groups = nextcloud.select_all_groups()

    printer("\n. create new groups...")
    known_codes = [g.gid for g in groups]
    for octo_group in Group.objects.filter(sync_to_nextcloud=True).exclude(
        rejman_code__in=known_codes
    ):
        printer(f"  + {octo_group.rejman_code} | {octo_group}")
        if not dry_run:
            nextcloud.insert_group(octo_group.rejman_code, octo_group.name)

    printer("\n. update groups...")
    octo_names = dict(
        Group.objects.filter(sync_to_nextcloud=True).values_list("rejman_code", "name")
    )
    for group in groups:
        if group.gid in octo_names and group.displayname != octo_names[group.gid]:
            printer(f"  + {group.displayname} -> {octo_names[group.gid]}")
            if not dry_run:
                nextcloud.update_group_name(group.gid, octo_names[group.gid])


def sync_group_members_to_nextcloud(nextcloud, *, dry_run=False, printer=print):
    members = nextcloud.select_all_group_members()

    managed_ids = Group.objects.filter(sync_to_nextcloud=True).values_list(
        "rejman_code", flat=True
    )
    members = {(m.gid, m.uid) for m in members if m.gid in managed_ids}

    octo_members = set(
        GroupMembership.objects.filter(group__sync_to_nextcloud=True).values_list(
            "group__rejman_code", "person__username_clean"
        )
    )

    printer("\n. adding missing members...")
    for gid, uid in sorted(octo_members - members):
        printer(f"  + {gid} | {uid}")
        if not dry_run:
            nextcloud.insert_group_user(gid, uid)

    printer("\n. removing orphaned members...")
    for gid, uid in sorted(members - octo_members):
        printer(f"  - {gid} | {uid}")
        if not dry_run:
            nextcloud.delete_group_user(gid, uid)


def sync_groups_to_keycloak(keydb, keyapi, *, dry_run=False, printer=print):
    groups = keydb.select_groups()
    groups = [(g[0], g[1], int(g[2])) for g in groups]
    refresh_groups = False

    printer("\n. fix merged groups...")
    known_ids = {g[2] for g in groups}
    octo_ids = set(Group.objects.values_list("id", flat=True))
    for group_id in known_ids - octo_ids:
        rejman_code = next(g[1] for g in groups if g[2] == group_id)
        octo_group = Group.objects.get(rejman_code=rejman_code)
        group = keyapi.select_group_by_name(rejman_code)
        printer(f"  `-- '{rejman_code}' updating old octopus_id to {octo_group.id}")
        if not dry_run:
            keyapi.update_group_attributes(group.id, {"octopus_id": octo_group.id})
        refresh_groups = True

    printer("\n. create new groups...")
    known_ids = [g[2] for g in groups]
    for octo_group in Group.objects.filter(sync_to_keycloak=True).exclude(
        id__in=known_ids
    ):
        printer(f"  + {octo_group.rejman_code} | {octo_group}")
        if not dry_run:
            # after group merge there may be group with old octopus_id
            old_group = keyapi.select_group_by_name(octo_group.rejman_code)
            if old_group:
                printer(f"  `-- updating old octopus_id to {octo_group.id}")
                keyapi.update_group_attributes(
                    old_group.id, {"octopus_id": octo_group.id}
                )
            else:
                keyapi.create_group(
                    octo_group.id, octo_group.rejman_code, octo_group.name
                )
                refresh_groups = True

    if refresh_groups:
        groups = keydb.select_groups()
        groups = [(g[0], g[1], int(g[2])) for g in groups]

    printer("\n. update groups...")
    octo_names = dict(
        Group.objects.filter(sync_to_keycloak=True).values_list("id", "rejman_code")
    )
    for id, name, octopus_id in groups:
        if name != octo_names[octopus_id]:
            printer(f"  + {name} -> {octo_names[octopus_id]}")
            if not dry_run:
                keyapi.update_group_name(id, octo_names[octopus_id])

    printer("\n. update groups titles...")
    group_ids = {rejman_code: id for id, rejman_code, title in groups}

    groups_titles = keydb.select_groups_titles()
    keycloak_titles = {(rejman_code, title) for id, rejman_code, title in groups_titles}
    octo_titles = set(
        Group.objects.filter(sync_to_keycloak=True).values_list("rejman_code", "name")
    )
    old_titles = dict(keycloak_titles)
    for rejman_code, title in octo_titles - keycloak_titles:
        old = old_titles.get(rejman_code, "")
        printer(f"  + {rejman_code}: {old} -> {title}")
        if not dry_run:
            keyapi.update_group_attributes(group_ids[rejman_code], {"title": title})


def sync_group_members_to_keycloak(keydb, keyapi, *, dry_run=False, printer=print):
    groups = keydb.select_groups()
    groups = [(g[0], g[1], int(g[2])) for g in groups]

    key_members = keydb.select_group_memberships()
    key_members = [(int(m[0]), m[1]) for m in key_members]

    all_members = GroupMembership.objects.filter(
        group__sync_to_keycloak=True
    ).values_list("group__id", "person__keycloak_id")

    printer("\n. update members...")
    for group_id, name, octopus_id in groups:
        group_members = {u for id, u in key_members if id == octopus_id}
        octo_members = {u for id, u in all_members if id == octopus_id}

        if group_members != octo_members:
            printer(f"  . {name}")

            missing = octo_members - group_members
            if missing:
                printer(f"    + {', '.join(missing)}")
                if not dry_run:
                    for user_id in missing:
                        keyapi.add_group_user(group_id, user_id)

            orphaned = group_members - octo_members
            if orphaned:
                printer(f"    - {', '.join(orphaned)}")
                if not dry_run:
                    for user_id in orphaned:
                        keyapi.remove_group_user(group_id, user_id)


def update_username_in_other_systems(person):
    from .tasks import (  # NOQA circular imports
        update_username_in_codimd,
        update_username_in_forum,
        update_username_in_keycloak,
        update_username_in_mailtrain,
    )

    if person.keycloak_id:
        update_username_in_keycloak.delay(person.keycloak_id, person.username)
    if person.forum_id:
        update_username_in_forum.delay(person.forum_id, person.username)
    if person.mailtrain_id:
        update_username_in_mailtrain.delay(person.mailtrain_id, person.username)
    if person.codimd_id:
        update_username_in_codimd.delay(person.codimd_id, person.username)
    # TODO Redmine
    # TODO Nextcloud


def finish_registration_by_keycloak(keydb, *, dry_run=False, printer=print):
    """
    Dokončí registrace pokud uživatel potvrdil email v Keycloaku místo odkazu z
    registračního emailu.
    """
    key_data = set(keydb.select_registration_emails())
    emails = [email for uid, email in key_data]
    for registration in Registration.objects.filter(
        person__registration_email__in=emails, is_finished=False
    ).select_related("person"):
        if not dry_run:
            registration.finish()
        printer(f" + {registration.person}")


def deactivate_user_in_other_systems(person):
    from .tasks import (  # NOQA circular imports
        deactivate_keycloak_user,
        deactivate_zulip_user,
    )

    if person.keycloak_id:
        deactivate_keycloak_user.delay(person.keycloak_id)
    if person.zulip_id:
        deactivate_zulip_user.delay(person.zulip_id)


def reactivate_user_in_other_systems(person):
    from .tasks import (  # NOQA circular imports
        reactivate_keycloak_user,
        reactivate_zulip_user,
    )

    if person.keycloak_id:
        reactivate_keycloak_user.delay(person.keycloak_id)
    if person.zulip_id:
        reactivate_zulip_user.delay(person.zulip_id)
