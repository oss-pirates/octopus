from django.conf import settings

from people.models import Person


def sync_registration_emails_from_keycloak(keycloak, *, dry_run=False, printer=print):
    key_data = set(keycloak.get_registration_emails())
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
