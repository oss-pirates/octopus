import warnings

from django.conf import settings
from django.core.management.base import BaseCommand
from sqlalchemy import exc as sa_exc

from people.models import Person

from ...zulipapi import ZulipAPI
from ...zulipdb import ZulipDB

MASSIVE_STREAM_IDS = [
    323,  # CF
    180,  # AO
    34,  # TO
    462,  # MO
    385,  # PO
    15,  # Podpalubí
    4,  # general
    1,  # announce
]


class Command(BaseCommand):
    help = "Resetuje uživatele Zulipu na hosta s výchozími kanály"

    def add_arguments(self, parser):
        parser.add_argument("zulip_ids", type=int, nargs="+")
        parser.add_argument(
            "--hard", action="store_true", help="Reset streams to default."
        )
        parser.add_argument(
            "--clean",
            action="store_true",
            help="Unsubscribe massive streams like CF or Podpalubi.",
        )
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        dry_run = options["dry"]
        hard_reset = options["hard"]
        clean_streams = options["clean"]

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=sa_exc.SAWarning)
            zdb = ZulipDB()
        zapi = ZulipAPI()

        default_stream_names = zapi.get_stream_names(settings.ZULIP_DEFAULT_STREAMS)
        massive_stream_names = zapi.get_stream_names(MASSIVE_STREAM_IDS)

        for zulip_id in options["zulip_ids"]:
            self.stdout.write(f"\nZulip ID {zulip_id}")
            try:
                person = Person.objects.get(zulip_id=zulip_id)
                self.stdout.write(f" - found person {person}")
            except Person.DoesNotExist:
                person = None
                self.stdout.write(f" - person with zulip_id {zulip_id} does not exist")

            if person and (person.is_member_like or person.is_supporter_like):
                self.stderr.write(f"wrong status {person.get_status_display}")
                return

            stream_names = sorted(zdb.select_stream_names(zulip_id))

            if not dry_run:
                self.stdout.write(" - changing role to guest")
                zapi.update_user(zulip_id, role=ZulipAPI.GUEST)

                if hard_reset:
                    self.stdout.write(f" - removing subscriptions: {stream_names}")
                    zapi.remove_subscriptions(zulip_id, stream_names)
                    self.stdout.write(
                        f" - adding default subscriptions: {default_stream_names}"
                    )
                    zapi.add_subscriptions(zulip_id, default_stream_names)

                elif clean_streams:
                    self.stdout.write(
                        f" - removing subscriptions: {massive_stream_names}"
                    )
                    zapi.remove_subscriptions(zulip_id, massive_stream_names)
