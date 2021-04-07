from datetime import datetime
from types import SimpleNamespace

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.utils import IntegrityError
from sqlalchemy import create_engine, text

from organization.models import Team, TeamMembership
from people.models import Person, PersonEvent

from ...keycloakdb import KeycloakDB


def get_people(conn):
    results = conn.execute(text("SELECT * FROM people;"))
    return results.fetchall()


def get_forum_data(conn):
    results = conn.execute(
        text(
            "SELECT user_id, user_email, username_clean, user_regdate FROM phpbb_users"
        ),
    )
    out = {}
    for row in results.fetchall():
        out[row.user_id] = row
        if row.user_email:
            out[row.user_email] = row
        if row.username_clean:
            out[row.username_clean] = row
    return out


def get_application_status(application):
    if application == "ANO":
        return Person.YES
    elif application == "NE":
        return Person.NO
    elif application == "SCAN":
        return Person.SCAN
    raise RuntimeError(f"chybná hodnota application: {application}")


def get_sex(gender):
    if gender == "M":
        return Person.MALE
    elif gender == "F":
        return Person.FEMALE
    else:
        return None


def fix_old_user_info(forum_data, old_user, stdout, stderr):
    if old_user.username:
        username = old_user.username.lower()
    else:
        username = None

    if not old_user.phpbb_id:
        stdout.write(
            f"\n# mssing phpbb_id for {old_user.id} {old_user.username} {old_user.email}"
        )
        if old_user.email in forum_data:
            stdout.write(f"  > found matching email {old_user.email}")
            old_user.phpbb_id = forum_data[old_user.email].user_id
        elif username in forum_data:
            stdout.write(f"  > found matching username {username}")
            old_user.phpbb_id = forum_data[username].user_id
        else:
            stderr.write(
                f"  # NOT FOUND phpbb_id for {old_user.id} {old_user.username} {old_user.email}"
            )
        stdout.write("")

    if not old_user.username:
        stdout.write(
            f"\n# mssing username for {old_user.id} {old_user.username} {old_user.email}"
        )
        if old_user.phpbb_id in forum_data:
            stdout.write(f"  > found matching forum ID {old_user.phpbb_id}")
            old_user.username = forum_data[old_user.phpbb_id].username_clean
        elif old_user.email in forum_data:
            stdout.write(f"  > found matching email {old_user.email}")
            old_user.username = forum_data[old_user.email].username_clean
        else:
            stderr.write(
                f"  # NOT FOUND username for {old_user.id} {old_user.username} {old_user.email}"
            )
        stdout.write("")

    if not old_user.email:
        stdout.write(
            f"\n# mssing email for {old_user.id} {old_user.username} {old_user.email}"
        )
        if old_user.phpbb_id in forum_data:
            stdout.write(f"  > found matching forum ID {old_user.phpbb_id}")
            old_user.email = forum_data[old_user.phpbb_id].user_email
        elif username in forum_data:
            stdout.write(f"  > found matching username {username}")
            old_user.email = forum_data[username].user_email
        else:
            stderr.write(
                f"  # NOT FOUND email for {old_user.id} {old_user.username} {old_user.email}"
            )
        stdout.write("")


def get_registration_email(forum_data, old_user, stdout, stderr):
    if old_user.phpbb_id in forum_data:
        forum_email = forum_data[old_user.phpbb_id].user_email
    elif old_user.username in forum_data:
        forum_email = forum_data[old_user.username].user_email
    else:
        forum_email = None

    if forum_email:
        if forum_email.endswith("@pirati.cz"):
            stderr.write(
                f"\n# pirati.cz forum email for {old_user.id} {old_user.username} {old_user.email} {forum_email}"
            )
        else:
            return forum_email

    if old_user.email:
        old_mail = clean(old_user.email)
        if old_mail.endswith("@pirati.cz"):
            stderr.write(
                f"\n# pirati.cz people email for {old_user.id} {old_user.username} {old_user.email} {forum_email}"
            )
        else:
            return old_mail

    return None


def get_registration_info(forum_data, old, note_default):
    if old.phpbb_id in forum_data:
        date = datetime.fromtimestamp(forum_data[old.phpbb_id].user_regdate)
        note = f"{note_default} (datum je z databáze fóra)"
    else:
        date = old.date_applied or old.date_voted or old.date_begin
        note = note_default
    return (date, note)


def get_applied_info(old, note_default):
    if old.date_applied:
        date = old.date_applied
        note = note_default
    elif old.date_voted:
        date = old.date_voted
        note = f"{note_default} (datum neznámé, použito datum přijetí)"
    else:
        date = old.date_begin
        note = f"{note_default} (datum neznámé, použito datum začátku členství)"
    return (date, note)


def get_voted_info(old, note_default):
    if old.date_voted:
        date = old.date_voted
        note = note_default
    else:
        date = old.date_begin
        note = f"{note_default} (datum neznámé, použito datum začátku členství)"
    return (date, note)


def get_death_info(old, note_default):
    if old.date_end:
        date = old.date_end
        note = note_default
    elif old.date_next:
        date = old.date_next
        note = f"{note_default} (datum záznamu neznámé, použito datum příští platby)"
    elif old.date_paid:
        date = old.date_paid
        note = f"{note_default} (datum záznamu neznámé, použito datum poslední platby)"
    else:
        date = old.date_begin
        note = f"{note_default} (datum záznamu neznámé, použito datum začátku členství)"
    return (date, note)


def clean(value):
    return value.strip() if value else None


def info(old):
    return f"{old.id} | {old.status} | {old.name} {old.surname}"


class Command(BaseCommand):
    help = "Naimportuje do databáze uživatele z databáze People"

    def add_arguments(self, parser):
        parser.add_argument(
            "-n",
            type=int,
            default=0,
            help="počet importovaných osob (0 = bez limitu)",
        )

    def handle(self, *args, **options):
        issues = {
            "no_mail": [],
            "unknown_reg_date": [],
            "wrong_status": [],
            "error": [],
        }

        if not settings.PEOPLE_DB_DSN:
            raise CommandError("V konfiguraci chybí PEOPLE_DB_DSN.")

        if not settings.FORUM_DB_DSN:
            raise CommandError("V konfiguraci chybí FORUM_DB_DSN.")

        engine_people = create_engine(settings.PEOPLE_DB_DSN)
        engine_forum = create_engine(settings.FORUM_DB_DSN)

        keycloak = KeycloakDB()

        with engine_people.connect() as conn:
            people_data = get_people(conn)

        with engine_forum.connect() as conn:
            forum_data = get_forum_data(conn)

        regions = {
            t.parent.people_db_id: t
            for t in Team.objects.filter(type=Team.KF).select_related("parent")
        }
        districts = {
            t.parent.people_db_id: t
            for t in Team.objects.filter(type=Team.MF).select_related("parent")
        }

        n = 0
        for old in people_data:
            old = SimpleNamespace(**old)

            if Person.objects.filter(people_db_id=old.id).exists():
                self.stdout.write(f". exists {info(old)}")
                continue

            fix_old_user_info(forum_data, old, self.stdout, self.stderr)

            registration_email = get_registration_email(
                forum_data, old, self.stdout, self.stderr
            )

            if not registration_email:
                issues["no_mail"].append(info(old))
                self.stderr.write(f"- skip missing registration email {info(old)}")
                continue

            if options["n"] and n == options["n"]:
                break

            username = clean(old.username)
            keycloak_id = None
            if username:
                key_user = keycloak.get_user_by_username(username.lower())
                if key_user:
                    keycloak_id = key_user._mapping["id"]

            self.stdout.write(f"+ import {info(old)}")

            person = Person()

            person.people_db_id = old.id
            person.forum_id = old.phpbb_id
            person.keycloak_id = keycloak_id
            person.registration_email = registration_email
            person.application_exists = get_application_status(old.application)
            person.note = clean(old.note) or ""
            person.can_be_contacted = old.status != "nekontaktovat"

            person.username = clean(old.username)
            person.official_first_name = clean(old.name)
            person.official_last_name = clean(old.surname)
            person.degree_before_name = clean(old.degree)
            person.degree_after_name = clean(old.degree2)
            person.phone = clean(old.phone)
            person.permanent_address_street = clean(old.street)
            person.permanent_address_city = clean(old.town)
            person.permanent_address_zip = clean(old.zip)
            person.contact_address_street = clean(old.contact_street)
            person.contact_address_city = clean(old.contact_town)
            person.contact_address_zip = clean(old.contact_zip)

            person.knowledge = clean(old.knowledge)
            person.occupation = clean(old.occupation)
            person.birth_date = old.birth
            person.official_sex = get_sex(old.gender)
            person.citizenship = clean(old.citizenship)

            jabber = clean(old.jabber)
            if jabber and jabber != "OK":
                if person.note:
                    person.note = f"{person.note}\n\njabber: {jabber}"
                else:
                    person.note = jabber

            person.last_payment = old.date_paid
            person.next_payment = old.date_next

            note_default = "import z databáze people"

            date_registered, note_registered = get_registration_info(
                forum_data, old, note_default
            )

            if not date_registered:
                issues["unknown_reg_date"].append(info(old))
                self.stderr.write(f"- skip unknown reg date {info(old)}")
                continue

            try:
                person.save()
            except IntegrityError as e:
                self.stderr.write(f"ERROR: {e}")
                continue

            n += 1

            # zpracování eventů

            PersonEvent.objects.create(
                person=person,
                event=PersonEvent.REGISTRATION,
                date=date_registered,
                note=note_registered,
                is_auto=True,
            )

            # eventy související s členstvím
            if old.date_begin and not (old.status == "regp" and not old.date_end):
                date_applied, note_applied = get_applied_info(old, note_default)
                PersonEvent.objects.create(
                    person=person,
                    event=PersonEvent.MEMBERSHIP_APPLIED,
                    date=date_applied,
                    note=note_applied,
                    is_auto=True,
                )

                date_voted, note_voted = get_voted_info(old, note_default)
                PersonEvent.objects.create(
                    person=person,
                    event=PersonEvent.MEMBERSHIP_ACCEPTED,
                    date=date_voted,
                    note=note_voted,
                    is_auto=True,
                )

                PersonEvent.objects.create(
                    person=person,
                    event=PersonEvent.MEMBERSHIP_APPLICATION,
                    date=old.date_begin,
                    note=note_default,
                    is_auto=True,
                )

                if old.date_begin != old.date_paid:
                    # datum první platby je neznáme, proto použijeme date_begin
                    PersonEvent.objects.create(
                        person=person,
                        event=PersonEvent.PAYMENT_DONE,
                        date=old.date_begin,
                        note=note_default,
                        is_auto=True,
                    )

                    # úprava auto eventu dle informací v people
                    begin_event = PersonEvent.objects.get(
                        person=person, event=PersonEvent.MEMBERSHIP_BEGIN
                    )
                    begin_event.date = old.date_begin
                    begin_event.note = note_default
                    begin_event.save()

                    if old.date_paid:
                        # poslední platba
                        PersonEvent.objects.create(
                            person=person,
                            event=PersonEvent.PAYMENT_DONE,
                            date=old.date_paid,
                            note=note_default,
                            is_auto=True,
                        )

                else:
                    PersonEvent.objects.create(
                        person=person,
                        event=PersonEvent.PAYMENT_DONE,
                        date=old.date_paid,
                        note=note_default,
                        is_auto=True,
                    )

                    # úprava auto eventu dle informací v people
                    begin_event = PersonEvent.objects.get(
                        person=person, event=PersonEvent.MEMBERSHIP_BEGIN
                    )
                    begin_event.date = old.date_paid
                    begin_event.note = note_default
                    begin_event.save()

                if old.status == "pozast-zadost":
                    if old.date_suspension:
                        PersonEvent.objects.create(
                            person=person,
                            event=PersonEvent.SUSPENSION_BEGIN,
                            date=old.date_suspension,
                            note=f"{note_default} (pozastaveno na žádost)",
                            is_auto=True,
                        )
                else:
                    if old.date_suspension:
                        PersonEvent.objects.create(
                            person=person,
                            event=PersonEvent.SUSPENSION_PAYMENT,
                            date=old.date_suspension,
                            note=note_default,
                            is_auto=True,
                        )
                        if old.date_renewal:
                            PersonEvent.objects.create(
                                person=person,
                                event=PersonEvent.SUSPENSION_PAYMENT_END,
                                date=old.date_renewal,
                                note=note_default,
                                is_auto=True,
                            )

                if old.date_end and old.date_end > old.date_begin:
                    if "vyloučen" in person.note:
                        PersonEvent.objects.create(
                            person=person,
                            event=PersonEvent.MEMBERSHIP_EXPULSED,
                            date=old.date_end,
                            note=note_default,
                            is_auto=True,
                        )
                    else:
                        PersonEvent.objects.create(
                            person=person,
                            event=PersonEvent.MEMBERSHIP_END,
                            date=old.date_end,
                            note=note_default,
                            is_auto=True,
                        )

            # zemřelí
            if old.status == "nezije":
                date_death, note_death = get_death_info(old, note_default)
                PersonEvent.objects.create(
                    person=person,
                    event=PersonEvent.DEATH,
                    date=date_death,
                    note=note_death,
                    is_auto=True,
                )

            person.refresh_from_db()

            # členství v týmech
            if (
                person.status in [Person.MEMBER, Person.SUSPENDED_MEMBER]
                and old.area_id != 130000
            ):
                kf = regions[old.area_id]
                TeamMembership.objects.create(
                    team=kf, person=person, role=TeamMembership.MEMBER
                )
                person.home_team = kf.parent
                if old.ms_id:
                    mf = districts[old.ms_id]
                    TeamMembership.objects.create(
                        team=mf, person=person, role=TeamMembership.MEMBER
                    )
                    person.home_team = mf.parent
                person.save()

            # check status podle událostí
            if person.status == Person.MEMBER and old.status != "clen":
                issues["wrong_status"].append(f"unexpected member: {info(old)}")

            if person.status == Person.SUSPENDED_MEMBER and old.status not in [
                "pozast-zadost",
                "pozast-neplatic",
            ]:
                issues["wrong_status"].append(f"unexpected suspension: {info(old)}")

            if person.status == Person.DEAD and old.status != "nezije":
                issues["wrong_status"].append(f"unexpected death: {info(old)}")

            if person.status == Person.SUPPORTER and old.status != "regp":
                issues["wrong_status"].append(f"unexpected supporter: {info(old)}")

            # TODO nastavit RegP dle fóra

            # TODO doplnit historické platby

            # TODO
            # notification_sent
            # reminder_sent

            # ingnorovat (bordel):
            #  - active
            #  - mentor_id
            #  - is_mentor
            #  - district_id
            #  - contact_district_id
            #  - updated_at

        self.stdout.write("\n\n" + "=" * 80)
        for key, values in issues.items():
            if values:
                self.stdout.write(f"\n{key}:\n\n")
                for v in values:
                    self.stdout.write(f"{v}\n")
        self.stdout.write("\n" + "=" * 80 + "\n\n")

        self.stdout.write(self.style.SUCCESS("Hotovo!"))
