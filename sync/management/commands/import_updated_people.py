from types import SimpleNamespace

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from sqlalchemy import create_engine

from applications.models import MembershipApplication

from .import_people import clean, get_application_status, get_people


class Command(BaseCommand):
    help = "Aktualizuje z People informace nových členů z přechodného období"

    def handle(self, *args, **options):

        if not settings.PEOPLE_DB_DSN:
            raise CommandError("V konfiguraci chybí PEOPLE_DB_DSN.")

        engine_people = create_engine(settings.PEOPLE_DB_DSN)
        with engine_people.connect() as conn:
            people_data = get_people(conn)

        old_data = [SimpleNamespace(**old) for old in people_data]

        applications = MembershipApplication.objects.filter(
            status=MembershipApplication.DONE
        ).select_related("person")

        for app in applications:
            person = app.person

            try:
                old = next(o for o in old_data if clean(o.username) == person.username)
            except StopIteration:
                print("- MISS", person)

            person.people_db_id = old.id
            person.application_exists = get_application_status(old.application)
            if not person.phone:
                person.phone = clean(old.phone)
            if not person.permanent_address_street:
                person.permanent_address_street = clean(old.street)
            if not person.permanent_address_city:
                person.permanent_address_city = clean(old.town)
            if not person.permanent_address_zip:
                person.permanent_address_zip = clean(old.zip)
            if not person.contact_address_street:
                person.contact_address_street = clean(old.contact_street)
            if not person.contact_address_city:
                person.contact_address_city = clean(old.contact_town)
            if not person.contact_address_zip:
                person.contact_address_zip = clean(old.contact_zip)
            if not person.knowledge:
                person.knowledge = clean(old.knowledge)
            if not person.occupation:
                person.occupation = clean(old.occupation)
            if not person.birth_date:
                person.birth_date = old.birth
            if not person.citizenship:
                person.citizenship = clean(old.citizenship)

            person.save()
            print("+", person)
