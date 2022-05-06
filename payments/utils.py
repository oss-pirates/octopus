from datetime import date

from django.db.models import OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce

from organization.models import Team, TeamMembership

from .models import Payment


def payments_sum(year):
    """
    Query expression vrací součet plateb členských příspěvků z určitého roku.

    Používá se v anotacích modelu Team.
    """
    end_of_year_active_memberships = Q(
        teammembership__in=Subquery(
            TeamMembership.objects.filter(team__id=OuterRef("id"))
            .active(date(year, 12, 31))
            .values("pk")
        )
    )

    # ověřujeme, že bylo ukončeno členství nejen v oblastním sdružení, ale i v
    # CF (mohl se jen přesunout do jiného sdružení)
    ended_memberships = Q(
        teammembership__in=Subquery(
            TeamMembership.objects.filter(team__id=OuterRef("id"))
            .filter(
                ended_at__year=year,
                person__in=Subquery(
                    TeamMembership.objects.filter(
                        team__type=Team.Type.CF, ended_at__year=year
                    ).values("person__pk")
                ),
            )
            .values("pk")
        )
    )

    return Coalesce(
        Sum(
            "teammembership__person__payment__amount",
            filter=(end_of_year_active_memberships | ended_memberships)
            & Q(teammembership__person__payment__status=Payment.Status.PAIRED)
            & Q(teammembership__person__payment__date__year=year),
        ),
        0,
    )
