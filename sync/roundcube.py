from unidecode import unidecode

from emails.models import EmailAccount


def make_person_vcard(person):
    return f"""BEGIN:VCARD
VERSION:3.0
N:{person.last_name};{person.first_name};;;
FN:{person.display_name}
EMAIL;TYPE=home:{person.pirate_email}
NICKNAME:{person.username}
X-DEPARTMENT:{person.home_team_full_name()}
END:VCARD"""


def make_group_vcard(group, email):
    return f"""BEGIN:VCARD
VERSION:3.0
N:{group.name};;;;
FN:{group.name}
EMAIL;TYPE=home:{email}
END:VCARD"""


def get_person_search_words(person):
    words = [
        person.first_name,
        person.last_name,
        person.pirate_email,
        person.username,
        person.region.name if person.region else None,
        person.district.name if person.district else None,
    ]
    words = (w.lower() for w in words if w)
    words = map(unidecode, words)
    return " ".join(words)


def get_group_search_words(group, email):
    words = [group.name, email]
    words = (w.lower() for w in words if w)
    words = map(unidecode, words)
    return " ".join(words)


def sync_global_contacts(roundcube_db, *, dry_run=False, printer=print):
    contacts = roundcube_db.select_contacts(roundcube_db.GAL_USER_ID)
    active_emails = {c.email for c in contacts if getattr(c, "del") == 0}
    deleted_emails = {c.email for c in contacts if getattr(c, "del") == 1}

    for account in EmailAccount.objects.filter(
        is_active=False, email__in=active_emails
    ):
        # delete contact
        printer(f" - {account}")
        contact = next(c for c in contacts if c.email == account.email)
        if not dry_run:
            roundcube_db.update_contact(contact.contact_id, **{"del": 1})

    # personal emails
    for account in EmailAccount.objects.filter(
        is_active=True, person__isnull=False
    ).select_related(
        "person", "person__home_team", "person__region", "person__district"
    ):
        person = account.person
        vcard = make_person_vcard(person)
        words = get_person_search_words(person)

        if account.email in deleted_emails:
            # undelete contact
            printer(f" A {account}")
            contact = next(c for c in contacts if c.email == account.email)
            if not dry_run:
                roundcube_db.update_contact(contact.contact_id, **{"del": 0})

        elif account.email not in active_emails:
            if account.email != person.pirate_email:
                printer(f" . {account} skip for {person} with {person.pirate_email}")
                continue

            # create contact
            printer(f" + {account}")
            if not dry_run:
                roundcube_db.insert_contact(
                    user_id=roundcube_db.GAL_USER_ID,
                    email=person.pirate_email,
                    name=person.display_name,
                    first_name=person.first_name,
                    last_name=person.last_name,
                    vcard=vcard,
                    words=words,
                )

        else:
            # update contact
            contact = next(c for c in contacts if c.email == account.email)
            if (
                contact.email != person.pirate_email
                or contact.name != person.display_name
                or contact.firstname != person.first_name
                or contact.surname != person.last_name
                or contact.vcard != vcard
                or contact.words != words
            ):
                printer(f" * {account}")
                if not dry_run:
                    roundcube_db.update_contact(
                        contact.contact_id,
                        email=person.pirate_email,
                        name=person.display_name,
                        firstname=person.first_name,
                        surname=person.last_name,
                        vcard=vcard,
                        words=words,
                    )

    # group emails
    for account in EmailAccount.objects.filter(
        is_active=True, group__isnull=False
    ).select_related("group"):
        group = account.group
        vcard = make_group_vcard(group, account.email)
        words = get_group_search_words(group, account.email)

        if account.email in deleted_emails:
            # undelete contact
            printer(f" A {account}")
            contact = next(c for c in contacts if c.email == account.email)
            if not dry_run:
                roundcube_db.update_contact(contact.contact_id, **{"del": 0})

        elif account.email not in active_emails:
            # create contact
            printer(f" + {account}")
            if not dry_run:
                roundcube_db.insert_contact(
                    user_id=roundcube_db.GAL_USER_ID,
                    email=account.email,
                    name=group.name,
                    vcard=vcard,
                    words=words,
                )

        else:
            # update contact
            contact = next(c for c in contacts if c.email == account.email)
            if (
                contact.email != account.email
                or contact.name != group.name
                or contact.vcard != vcard
                or contact.words != words
            ):
                printer(f" * {account}")
                if not dry_run:
                    roundcube_db.update_contact(
                        contact.contact_id,
                        email=account.email,
                        name=group.name,
                        vcard=vcard,
                        words=words,
                    )
