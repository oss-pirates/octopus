import math
from datetime import date

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from sqlalchemy import create_engine, text

from organization.models import Team, TeamMembership

from ...models import Person, PersonEvent

IMPORT_LIMIT = 0


def create_regions():
    party, _ = Team.objects.get_or_create(
        type=Team.PARTY,
        defaults={
            "team": Team.PARTY,
            "name": "Piráti",
        },
    )

    regions = [
        (130100, "KS Praha"),
        (130200, "KS Karlovarský kraj"),
        (130300, "KS Olomoucký kraj"),
        (130400, "KS Moravskoslezský kraj"),
        (130500, "KS Zlínský kraj"),
        (130600, "KS Jihomoravský kraj"),
        (130700, "KS Vysočina"),
        (130800, "KS Pardubický kraj"),
        (130900, "KS Královéhradecký kraj"),
        (131000, "KS Ústecký kraj"),
        (131100, "KS Liberecký kraj"),
        (131200, "KS Jihočeský kraj"),
        (131300, "KS Plzeňský kraj"),
        (131400, "KS Středočeský kraj"),
    ]

    out = {}
    for id, name in regions:
        ks, created = Team.objects.get_or_create(
            people_db_id=id,
            type=Team.KS,
            defaults={
                "type": Team.KS,
                "people_db_id": id,
                "name": name,
                "parent": party,
            },
        )

        if created:
            print("+", ks)
        else:
            print(" ", ks)

        kf, _ = Team.objects.get_or_create(
            parent__people_db_id=id,
            type=Team.KF,
            defaults={
                "type": Team.KF,
                "name": f"{name} - členové",
                "parent": ks,
            },
        )

        if created:
            print("+", kf)
        else:
            print(" ", kf)

        out[id] = kf

    return out


def create_districts(data, regions):
    out = {}

    for old in data:
        name = old.name.strip()

        if name.startswith("Zrušeno"):
            name = f"Zrušeno - MS {name[10:]}"
        else:
            name = f"MS {name}"

        if old.id > 99000000:
            region_id = int(math.floor((old.id - 99000000) / 100) * 100)
        else:
            region_id = int(math.floor(old.id / 100) * 100)

        ms, created = Team.objects.get_or_create(
            people_db_id=old.id,
            type=Team.MS,
            defaults={
                "name": name,
                "people_db_id": old.id,
                "type": Team.MS,
                "parent": regions[region_id].parent,
            },
        )

        if created:
            print("+", ms)
        else:
            print(" ", ms)

        mf, created = Team.objects.get_or_create(
            parent__people_db_id=old.id,
            type=Team.MF,
            defaults={
                "type": Team.MF,
                "name": f"{name} - členové",
                "parent": ms,
            },
        )

        if created:
            print("+", mf)
        else:
            print(" ", mf)

        out[old.id] = mf

    return out


def get_people(conn):
    results = conn.execute(text("SELECT * FROM people"))
    return results.fetchall()


def get_districts(conn):
    results = conn.execute(text("SELECT * FROM ms"))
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

        regions = create_regions()

        engine = create_engine(settings.PEOPLE_DB_DSN)

        with engine.connect() as conn:
            districts_data = get_districts(conn)

        districts = create_districts(districts_data, regions)

        with engine.connect() as conn:
            people_data = get_people(conn)

        n = 0
        for old in people_data:

            if Person.objects.filter(people_db_id=old.id).exists():
                self.stdout.write(
                    f"  already imported {old.id} | {old.status} | {old.name} {old.surname}"
                )
                continue

            # TODO pořešit lidi a ostatními statusy
            if old.status != "clen":
                self.stdout.write(
                    f"- skip {old.id} | {old.status} | {old.name} {old.surname}"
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
