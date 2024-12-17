from django.db.models import Count, Q

from applications.models import MembershipApplication


def ratio(a, b):
    if a + b > 0:
        return int(round(b / (a + b), 2) * 100)
    return 0


def membership_applications_count(region, with_note, since=None):
    qs = MembershipApplication.objects.filter(Q(team=region) | Q(team__region=region))

    if since is None:
        qs = qs.exclude(person__datednote__isnull=with_note)
    else:
        qs = qs.filter(created_at__gte=since)

        qs = qs.annotate(
            note_count=Count(
                "person__datednote",
                filter=Q(person__datednote__date__gte=since),
                distinct=True,
            )
        )

        if with_note:
            qs = qs.filter(note_count__gt=0)
        else:
            qs = qs.filter(note_count=0)

    return qs.distinct().only("id").count()
