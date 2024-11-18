from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db.models import Count
from django.db.models.functions import ExtractIsoYear, ExtractWeek

from ...models import PersonEvent

EVENTS = (
    PersonEvent.Event.MEMBERSHIP_APPLIED,
    PersonEvent.Event.MEMBERSHIP_BEGIN,
    PersonEvent.Event.MEMBERSHIP_END,
    PersonEvent.Event.SUSPENSION_BEGIN,
    PersonEvent.Event.SUSPENSION_END,
    PersonEvent.Event.SUSPENSION_PAYMENT,
    PersonEvent.Event.SUSPENSION_PAYMENT_END,
    PersonEvent.Event.SUPPORTER_APPLIED,
    PersonEvent.Event.SUPPORTER_BEGIN,
    PersonEvent.Event.SUPPORTER_END,
)


def weekly_count(event):
    return (
        PersonEvent.objects.filter(event=event)
        .annotate(year=ExtractIsoYear("date"))
        .annotate(week=ExtractWeek("date"))
        .values("year", "week")
        .annotate(week_total=Count("id"))
        .order_by("year", "week")
    )


def make_key(year, week):
    return f"{year}_{week:02}"


def get_weeks():
    dt = date(2009, 1, 1)
    end = date(date.today().year, 12, 31)

    while dt <= end:
        year, week, _ = dt.isocalendar()
        yield year, week
        dt += timedelta(weeks=1)


def prepare_counter():
    counter = {}
    for year, week in get_weeks():
        counter[make_key(year, week)] = 0
    return counter


def get_counts(event):
    counter = prepare_counter()
    qs = weekly_count(event)
    for i in qs:
        counter[make_key(i["year"], i["week"])] = i["week_total"]
    return counter


def get_values(counter):
    for k in sorted(counter.keys()):
        yield counter[k]


class Command(BaseCommand):
    help = "Exportuje statistiky osob"

    def handle(self, *args, **options):
        headers = []
        datasets = []
        for event in EVENTS:
            counter = get_counts(event)
            if not datasets:
                datasets.append(sorted(counter.keys()))
                headers.append("týden")
            datasets.append(get_values(counter))
            headers.append(event.label)

        print(",".join(headers))
        for row in zip(*datasets):
            print(",".join(map(str, row)))
