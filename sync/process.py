from django.conf import settings

from people.models import Person


def sync_registration_emails_from_keycloak(keydb, *, dry_run=False, printer=print):
    """
    Synchronizuje registrační emaily z Keycloak do Chobotnice
    """
    key_data = set(keydb.get_registration_emails())
    oct_data = set(Person.objects.values_list("keycloak_id", "registration_email"))
    diff = oct_data - key_data

    key_dict = dict(key_data)

    for keycloak_id, email in diff:
        new_email = key_dict.get(keycloak_id)

        if not new_email:
            continue

        banned = False
        for ending in settings.BANNED_REGISTRATION_EMAILS:
            if new_email.endswith(ending):
                printer(f" - banned email for {keycloak_id}: {new_email}")
                banned = True
        if banned:
            continue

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
    forum_data = set(forum.get_registration_emails())
    diff = forum_data - oct_data

    oct_dict = dict(oct_data)

    for forum_id, email in diff:
        new_email = oct_dict.get(forum_id)

        if not new_email:
            continue

        if not dry_run:
            forum.set_email(forum_id, new_email)

        printer(f" + {forum_id:5d}: {email} -> {new_email}")
