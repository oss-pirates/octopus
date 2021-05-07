from datetime import date

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from people.models import PersonEvent

from .automation import transfer_membership


def transfer_person(person, team, user=None):
    """
    Převede osobu pod jiné domácí sdružení včetně souvisejích změn příslušnosti
    RegP a členů v týmech příznivců a fór. A taky přesune nové žádosti pod nové
    sdružení.
    """
    old_name = person.home_team_full_name()
    transfer_membership(person, team)
    person.refresh_from_db()
    new_name = person.home_team_full_name()

    PersonEvent.objects.create(
        person=person,
        date=date.today(),
        event=PersonEvent.TRANSFER,
        is_auto=False,
        set_by=user,
        note=f"{old_name} => {new_name}",
    )

    for application in person.verificationapplication_set.filter(
        status=VerificationApplication.NEW
    ):
        application.team = team
        application.save()

    for application in person.supporterapplication_set.filter(
        status=SupporterApplication.NEW
    ):
        application.team = team
        application.save()

    for application in person.membershipapplication_set.filter(
        status=MembershipApplication.NEW
    ):
        application.team = team
        application.save()
