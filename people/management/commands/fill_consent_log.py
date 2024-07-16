from django.core.management.base import BaseCommand

from ...models import Person, PersonConsentLog

FIELDS = (
    "contact_by_koks",
    "contact_for_donations",
    "sms_voting",
    "sms_for_cf",
    "sms_info",
)


class Command(BaseCommand):
    help = "Nahraje do databáze souhlasy osob"

    def handle(self, *args, **options):
        total = Person.objects.count()
        n = 0

        for p in Person.objects.all():
            n += 1
            title_print = False

            user = p.user_set.first()
            if not user:
                continue

            old = None
            for h in p.history.all().order_by("history_date"):
                if not old:
                    old = h
                    continue

                diff = h.diff_against(old)
                for change in diff.changes:
                    if change.field in FIELDS and h.history_user == user:
                        if change.new is True:
                            action = PersonConsentLog.Action.GIVE
                        else:
                            action = PersonConsentLog.Action.REVOKE

                        if not title_print:
                            print(f"{n}/{total} :: {p}")
                            title_print = True

                        print("  -", h.history_date, "|", action, "|", change.field)

                        cl = PersonConsentLog.objects.create(
                            consent=change.field,
                            action=action,
                            person=p,
                        )
                        cl.created_at = h.history_date
                        cl.save()

                old = h
