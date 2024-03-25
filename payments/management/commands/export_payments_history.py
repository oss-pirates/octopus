import csv
import logging
from datetime import datetime, timezone

from django.core.management.base import BaseCommand

from organization.models import TeamMembership
from payments.models import Payment
from people.models import Person

logger = logging.getLogger()


def format_others(pay):
    return f"{pay.get_status_display()}: {pay.date}: {pay.amount} Kč"


class Command(BaseCommand):
    help = "Exportuje přehled plateb členských příspěvků za celý rok."

    def add_arguments(self, parser):
        parser.add_argument("year", type=int)
        parser.add_argument("output_file")

    def handle(self, *args, **options):
        year = options["year"]
        output_file = options["output_file"]

        year_begin = datetime(year, 1, 1, tzinfo=timezone.utc)
        year_end = datetime(year, 12, 31, 23, 59, 59, tzinfo=timezone.utc)

        people_ids = set(
            TeamMembership.objects.filter(team__shortcut="CF")
            .active(year_begin.date())
            .values_list("person_id", flat=True)
        )
        people_ids |= set(
            TeamMembership.objects.filter(team__shortcut="CF")
            .active(year_end.date())
            .values_list("person_id", flat=True)
        )

        people = Person.objects.filter(id__in=people_ids)

        with open(output_file, "w", newline="") as csvfile:
            out = csv.writer(csvfile)

            out.writerow(
                [
                    "id",
                    "jméno",
                    "příjmení",
                    "status 1.1.",
                    "status 31.12.",
                    "kraj 31.12.",
                    "zaplaceno 1",
                    "částka 1",
                    "zaplaceno 2",
                    "částka 2",
                    "vrácená 1",
                    "částka 1",
                    "vrácená 2",
                    "částka 2",
                    "jiné",
                ]
            )

            for p in people:
                try:
                    p_begin = p.history.as_of(year_begin)
                except Person.DoesNotExist:
                    p_begin = p.history.earliest()

                p_end = p.history.as_of(year_end)

                data = [
                    p.id,
                    p.official_first_name or p_begin.official_first_name,
                    p.official_last_name or p_begin.official_last_name,
                ]

                # status na začátku a na konci roku
                data.append(p_begin.get_status_display())
                data.append(p_end.get_status_display())
                data.append(
                    p_end.region.shortcut if p_end.region else p_begin.region.shortcut
                )

                others = []

                # spárované platby
                try:
                    pay = Payment.objects.get(
                        person=p, date__year=year, status=Payment.Status.PAIRED
                    )
                    data += [pay.date, pay.amount, "", ""]
                except Payment.DoesNotExist:
                    data += ["", "", "", ""]
                except Payment.MultipleObjectsReturned:
                    payments = list(
                        Payment.objects.filter(
                            person=p, date__year=year, status=Payment.Status.PAIRED
                        ).order_by("date")
                    )

                    pay = payments[0]
                    data += [pay.date, pay.amount]
                    pay = payments[1]
                    data += [pay.date, pay.amount]

                    for pay in payments[2:]:
                        others.append(format_others(pay))

                # opakované/vrácené platby
                try:
                    pay = Payment.objects.get(
                        person=p, date__year=year, status=Payment.Status.RETURNED
                    )
                    data += [pay.date, pay.amount, "", ""]
                except Payment.DoesNotExist:
                    data += ["", "", "", ""]
                except Payment.MultipleObjectsReturned:
                    payments = list(
                        Payment.objects.filter(
                            person=p, date__year=year, status=Payment.Status.RETURNED
                        ).order_by("date")
                    )

                    pay = payments[0]
                    data += [pay.date, pay.amount]
                    pay = payments[1]
                    data += [pay.date, pay.amount]

                    for pay in payments[2:]:
                        others.append(format_others(pay))

                # ostatní platby
                payments = (
                    Payment.objects.filter(person=p, date__year=year)
                    .exclude(
                        status__in=[Payment.Status.PAIRED, Payment.Status.RETURNED],
                    )
                    .order_by("date")
                )
                for pay in payments:
                    others.append(format_others(pay))
                data.append("; ".join(others))

                out.writerow(data)
