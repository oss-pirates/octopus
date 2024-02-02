from datetime import date

from django.db.models import Count, Q

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from people.models import PersonEvent

from .automation import transfer_membership
from .config import TYPE_CONFIGS
from .models import Team


def transfer_person(person, team, user=None):
    """
    Převede osobu pod jiné domácí sdružení včetně souvisejích změn příslušnosti
    RegP a členů v týmech příznivců a fór. A taky přesune nové žádosti pod nové
    sdružení.
    """
    transfer_date = date.today()
    old_name = person.home_team_full_name()
    transfer_membership(person, team, transfer_date)
    person.refresh_from_db()
    new_name = person.home_team_full_name()

    PersonEvent.objects.create(
        person=person,
        date=transfer_date,
        event=PersonEvent.Event.TRANSFER,
        is_auto=False,
        set_by=user,
        note=f"{old_name} => {new_name}",
    )

    for application in person.verificationapplication_set.filter(
        status__in=[
            VerificationApplication.Status.NEW,
            VerificationApplication.Status.INACTIVE,
        ]
    ):
        application.team = team
        application.save()

    for application in person.supporterapplication_set.filter(
        status__in=[
            SupporterApplication.Status.NEW,
            SupporterApplication.Status.INACTIVE,
        ]
    ):
        application.team = team
        application.save()

    for application in person.membershipapplication_set.filter(
        status__in=[
            MembershipApplication.Status.NEW,
            MembershipApplication.Status.INACTIVE,
        ]
    ):
        application.team = team
        application.save()


def create_default_district_teams(district):
    if district.type != Team.Type.MS:
        raise ValueError(
            f"Wrong team type '{district.type}'. Expected '{Team.Type.MS}'."
        )

    prefix = district.type_config.name_prefix
    if not district.name.startswith(prefix):
        raise ValueError(
            f"Wrong prefix in team name '{district.name}'. Expected '{prefix}'."
        )

    name = district.name[len(prefix) :]

    Team.objects.create(
        type=Team.Type.MF,
        parent=district,
        name=f"{TYPE_CONFIGS[Team.Type.MF].name_prefix}{name}",
    )
    Team.objects.create(
        type=Team.Type.PMS,
        parent=district,
        name=f"{TYPE_CONFIGS[Team.Type.PMS].name_prefix}{name}",
    )
    Team.objects.create(
        type=Team.Type.MS_REGP,
        parent=district,
        name=f"{TYPE_CONFIGS[Team.Type.MS_REGP].name_prefix}{name}",
    )


def team_members_count(when=None):
    """
    Query expression vrací počet aktivních členů týmu.

    Používá se v anotacích modelu Team.
    """
    if when is None:
        when = date.today()

    return Count(
        "membership__person",
        filter=(
            Q(membership__is_suspended=False)
            & (Q(membership__started_at=None) | Q(membership__started_at__lte=when))
            & (Q(membership__ended_at=None) | Q(membership__ended_at__gte=when))
        ),
        distinct=True,
    )


def team_suspended_count(when=None):
    """
    Query expression vrací počet pozastavených členů týmu.

    Používá se v anotacích modelu Team.
    """
    if when is None:
        when = date.today()

    return Count(
        "membership__person",
        filter=(
            Q(membership__is_suspended=True)
            & (Q(membership__started_at=None) | Q(membership__started_at__lte=when))
            & (Q(membership__ended_at=None) | Q(membership__ended_at__gte=when))
        ),
        distinct=True,
    )
