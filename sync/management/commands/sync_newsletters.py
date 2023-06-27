from django.core.management.base import BaseCommand

from ...connections import mailtrain_api, nalodeni_db
from ...mailtrain import sync_subs_from_nalodeni_to_mailtrain
from ...utils import Timer


class Command(BaseCommand):
    help = "Synchronizace odběratelů neesletterů"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )
        parser.add_argument("nalodeni_news_id", type=int)
        parser.add_argument("mailtrain_cid", type=str)

    def handle(self, *args, **options):
        dry_run = options["dry"]
        tim = Timer(self.stdout.write)

        self.stdout.write("\nSync odběratelů newsletterů z Nalodění do Mailtrainu...")
        sync_subs_from_nalodeni_to_mailtrain(
            nalodeni_db,
            mailtrain_api,
            options["nalodeni_news_id"],
            options["mailtrain_cid"],
            dry_run=dry_run,
            printer=self.stdout.write,
        )
        tim.print_elapsed()
