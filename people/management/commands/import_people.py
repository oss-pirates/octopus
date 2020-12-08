from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from sqlalchemy import create_engine, text

from organization.models import Team, TeamMembership

from ...models import Person, PersonEvent

IMPORT_LIMIT = 10


def get_people(conn):
    results = conn.execute(text("SELECT * FROM people"))
    return results.fetchall()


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
    raise RuntimeError(f"chybná hodnota gender: {gender}")


def clean(value):
    return value.strip() if value else None


class Command(BaseCommand):
    help = "Naimportuje do databáze uživatele z databáze People"

    def handle(self, *args, **options):
        if not settings.PEOPLE_DB_DSN:
            raise CommandError("V konfiguraci chybí PEOPLE_DB_DSN.")

        engine = create_engine(settings.PEOPLE_DB_DSN)

        with engine.connect() as conn:
            people_data = get_people(conn)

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

            if Person.objects.filter(people_db_id=old.id).exists():
                self.stdout.write(
                    f"  exists {old.id} | {old.status} | {old.name} {old.surname}"
                )
                continue

            # TODO pořešit lidi a ostatními statusy
            if old.status != "clen":
                self.stdout.write(
                    f"- skip   {old.id} | {old.status} | {old.name} {old.surname}"
                )
                continue

            n += 1
            if IMPORT_LIMIT and n == IMPORT_LIMIT:
                break

            self.stdout.write(
                f"+ import {old.id} | {old.status} | {old.name} {old.surname}"
            )

            person = Person()

            person.people_db_id = old.id
            person.forum_id = old.phpbb_id
            person.application_exists = get_application_status(old.application)
            person.note = clean(old.note) or ""

            person.username = clean(old.username)
            person.official_first_name = clean(old.name)
            person.official_last_name = clean(old.surname)
            person.degree_before_name = clean(old.degree)
            person.degree_after_name = clean(old.degree2)
            person.registration_email = clean(old.email)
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

            person.save()

            # zpracování eventů

            note_default = "import z databáze people"

            # TODO zjistit datum registrace z fóra
            date_registered = old.date_applied or old.date_voted or old.date_begin
            PersonEvent.objects.create(
                person=person,
                event=PersonEvent.REGISTRATION,
                date=date_registered,
                note=f"{note_default} (datum je z fóra)",
                is_auto=True,
            )

            if old.date_applied:
                date_applied = old.date_applied
                note_applied = note_default
            elif old.date_voted:
                date_applied = old.date_voted
                note_applied = f"{note_default} (datum neznámé, použito datum přijetí)"
            else:
                date_applied = old.date_begin
                note_applied = (
                    f"{note_default} (datum neznámé, použito datum začátku členství)"
                )

            PersonEvent.objects.create(
                person=person,
                event=PersonEvent.MEMBERSHIP_APPLIED,
                date=date_applied,
                note=note_applied,
                is_auto=True,
            )

            if old.date_voted:
                date_voted = old.date_voted
                note_voted = note_default
            else:
                date_voted = old.date_begin
                note_voted = (
                    f"{note_default} (datum neznámé, použito datum začátku členství)"
                )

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

            # TODO potřebujem reálné datum platby
            PersonEvent.objects.create(
                person=person,
                event=PersonEvent.PAYMENT_DONE,
                date=old.date_begin,
                note="FAKE! z nehotového importu",
                is_auto=True,
            )

            # úprava auto eventu dle informací v people
            begin_event = PersonEvent.objects.get(
                person=person, event=PersonEvent.MEMBERSHIP_BEGIN
            )
            begin_event.date = old.date_begin
            begin_event.note = note_default
            begin_event.save()

            # TODO
            # date_paid
            # date_next
            # date_end
            # date_suspension
            # date_renewal
            # notification_sent
            # reminder_sent

            # TODO check status podle událostí
            # status

            # ingnorovat (bordel):
            #  - active
            #  - mentor_id
            #  - is_mentor
            #  - district_id
            #  - contact_district_id
            #  - updated_at

            # členství v týmech
            # TODO pořešit nečleny
            kf = regions[old.area_id]
            TeamMembership.objects.create(
                team=kf, person=person, role=TeamMembership.MEMBER
            )
            if old.ms_id:
                mf = districts[old.ms_id]
                TeamMembership.objects.create(
                    team=mf, person=person, role=TeamMembership.MEMBER
                )

        self.stdout.write(self.style.SUCCESS("Hotovo!"))
