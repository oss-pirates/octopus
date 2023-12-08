from django.conf import settings
from django.core.management.base import BaseCommand

from people.models import Person

from ...connections import zulip_api, zulip_db

MASSIVE_STREAM_IDS = [
    323,  # CF
    180,  # AO
    34,  # TO
    462,  # MO
    385,  # PO
    15,  # Podpalubí
    4,  # general
    1,  # announce
    255,  # Příprava členských podnětů
    445,  # Senioři na palubě
    1535,  # Fediverse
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

        default_stream_names = zulip_api.get_stream_names(
            settings.ZULIP_DEFAULT_STREAMS
        )
        massive_stream_names = zulip_api.get_stream_names(MASSIVE_STREAM_IDS)

        for zulip_id in options["zulip_ids"]:
            self.stdout.write(f"\nZulip ID {zulip_id}")
            try:
                person = Person.objects.get(zulip_id=zulip_id)
                self.stdout.write(f" - found person {person}")
            except Person.DoesNotExist:
                person = None
                self.stdout.write(f" - person with zulip_id {zulip_id} does not exist")

            if person and (person.is_member_like or person.is_supporter_like):
                self.stderr.write(f"wrong status {person.get_status_display()}")
                return

            stream_names = sorted(zulip_db.select_stream_names(zulip_id))

            if not dry_run:
                self.stdout.write(" - changing role to guest")
                zulip_api.update_user(zulip_id, role=zulip_api.GUEST)

                if hard_reset:
                    self.stdout.write(f" - removing subscriptions: {stream_names}")
                    zulip_api.remove_subscriptions(zulip_id, stream_names)
                    self.stdout.write(
                        f" - adding default subscriptions: {default_stream_names}"
                    )
                    zulip_api.add_subscriptions(zulip_id, default_stream_names)

                elif clean_streams:
                    self.stdout.write(
                        f" - removing subscriptions: {massive_stream_names}"
                    )
                    zulip_api.remove_subscriptions(zulip_id, massive_stream_names)
