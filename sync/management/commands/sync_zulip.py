import warnings

from django.core.management.base import BaseCommand
from sqlalchemy import exc as sa_exc

from notifications.models import Notification
from people.models import Person

from ...process import make_zulip_email, make_zulip_name
from ...utils import Timer
from ...zulipapi import ZulipAPI
from ...zulipdb import ZulipDB

TRANSFER_MESSAGE = "Váš Zulip účet byl automaticky převeden na přihlašování přes Pirátskou identitu (místo emailu a hesla)."
TRANSFER_SUBJECT = "Převod Zulip účtu na Pirátskou identitu"
TRANSFER_EMAIL = """Dobrý den,

Váš Pirátský Zulip účet na zulip.pirati.cz byl automaticky převeden na přihlašování přes Pirátskou identitu (místo emailu a hesla).

S pozdravem, Technický odbor, Piráti
"""


def get_keycloak_id(delivery_email):
    return delivery_email.split("@")[0]


def pair_sso_users_with_people(zulip_users, *, dry_run=False, printer=print):
    data = {
        get_keycloak_id(u.delivery_email): u
        for u in zulip_users
        if u.delivery_email.endswith("@zulip.pirati.cz")
    }
    for person in Person.objects.filter(zulip_id=None, keycloak_id__in=data.keys()):
        user = data[person.keycloak_id]
        person.zulip_id = user.id
        if not dry_run:
            person.save_without_historical_record()
        printer(f" + set zulip_id {user.id:4d} for {person}")


def transfer_users_to_sso(zulip_users, zdb, zapi, *, dry_run=False, printer=print):
    data = {
        u.delivery_email.lower(): u
        for u in zulip_users
        if not u.delivery_email.endswith("@zulip.pirati.cz")
    }
    for person in Person.objects.filter(
        zulip_id=None, registration_email_clean__in=data.keys()
    ):
        user = data[person.registration_email_clean]
        delivery_email = make_zulip_email(person)
        person.zulip_id = user.id
        if not dry_run:
            zdb.update_delivery_email(user.id, delivery_email)
            person.save_without_historical_record()
            zapi.send_message_to_user(user.id, TRANSFER_MESSAGE)
            email = Notification.objects.create(
                subject=TRANSFER_SUBJECT,
                body=TRANSFER_EMAIL,
                recipient=person.registration_email,
                person=person,
            )
            try:
                email.send()
            except:
                pass
        printer(f" + transfer to SSO zulip_id {user.id:4d} for {person}")


def sync_emails_to_zulip(zulip_users, zdb, *, dry_run=False, printer=print):
    zulip_data = {(u.id, u.delivery_email) for u in zulip_users}
    oct_data = {
        (p.zulip_id, make_zulip_email(p)) for p in Person.objects.exclude(zulip_id=None)
    }
    diff = zulip_data - oct_data

    oct_dict = dict(oct_data)

    for zulip_id, email in diff:
        new_email = oct_dict.get(zulip_id)

        if not new_email:
            continue

        if not dry_run:
            zdb.update_delivery_email(zulip_id, new_email)

        printer(f" + {zulip_id:5d}: {email} -> {new_email}")


def sync_names_to_zulip(zulip_users, zapi, *, dry_run=False, printer=print):
    zulip_data = {(u.id, u.full_name) for u in zulip_users}
    oct_data = {
        (p.zulip_id, make_zulip_name(p)) for p in Person.objects.exclude(zulip_id=None)
    }
    diff = zulip_data - oct_data

    oct_dict = dict(oct_data)

    for zulip_id, name in diff:
        new_name = oct_dict.get(zulip_id)

        if not new_name:
            continue

        if not dry_run:
            zapi.update_user(zulip_id, full_name=new_name)

        printer(f" + {zulip_id:5d}: {name} -> {new_name}")


def sync_roles_to_zulip(zulip_users, zapi, *, dry_run=False, printer=print):
    guest_ids = [u.id for u in zulip_users if u.role == ZulipAPI.GUEST]

    for person in Person.objects.members_like().filter(zulip_id__in=guest_ids):
        if not dry_run:
            zapi.update_user(person.zulip_id, role=ZulipAPI.MEMBER)
        printer(f" + set 'member' for member {person}")

    for person in Person.objects.supporters_like().filter(zulip_id__in=guest_ids):
        if not dry_run:
            zapi.update_user(person.zulip_id, role=ZulipAPI.MEMBER)
        printer(f" + set 'member' for supporter {person}")


class Command(BaseCommand):
    help = "Synchronizuje uživatele Zulipu"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        tim = Timer(self.stdout.write)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=sa_exc.SAWarning)
            zdb = ZulipDB()
        zapi = ZulipAPI()
        users = zdb.select_users()

        self.stdout.write("Spárování existujících SSO účtů s osobami...")
        pair_sso_users_with_people(
            users, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Přesun identifikovatelných účtů na SSO...")
        transfer_users_to_sso(
            users, zdb, zapi, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync emailů do Zulipu...")
        sync_emails_to_zulip(
            users, zdb, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync jmen do Zulipu...")
        sync_names_to_zulip(
            users, zapi, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()

        self.stdout.write("Sync rolí do Zulipu...")
        sync_roles_to_zulip(
            users, zapi, dry_run=options["dry"], printer=self.stdout.write
        )
        tim.print_elapsed()
