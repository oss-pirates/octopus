from datetime import date

import pytest

from organization.models import Team

from ..models import Payment
from ..utils import payments_sum

pytestmark = pytest.mark.django_db


def test_payments_sum__nothing(teams_set):
    result = set(
        Team.objects.filter(type=Team.Type.KF)
        .annotate(payments_2021=payments_sum(2021))
        .values_list("name", "payments_2021")
    )
    assert result == {("KF A", 0), ("KF B", 0)}


def test_payments_sum(
    teams_set, person_factory, team_membership_factory, payment_factory
):
    # člen s opakovanou platbou
    p1 = person_factory()
    team_membership_factory(person=p1, team=teams_set["cf"])
    team_membership_factory(person=p1, team=teams_set["kf_a"])
    payment_factory(
        person=p1, amount=200, date=date(2020, 5, 1), status=Payment.Status.PAIRED
    )
    payment_factory(
        person=p1, amount=200, date=date(2021, 5, 7), status=Payment.Status.PAIRED
    )
    payment_factory(
        person=p1, amount=200, date=date(2021, 5, 9), status=Payment.Status.REPEATED
    )

    # změnil KS
    p2 = person_factory()
    team_membership_factory(person=p2, team=teams_set["cf"])
    team_membership_factory(
        person=p2, team=teams_set["kf_a"], ended_at=date(2021, 2, 3)
    )
    team_membership_factory(
        person=p2, team=teams_set["kf_b"], started_at=date(2021, 2, 4)
    )
    payment_factory(
        person=p2, amount=1000, date=date(2020, 7, 2), status=Payment.Status.PAIRED
    )
    payment_factory(
        person=p2, amount=1000, date=date(2021, 7, 6), status=Payment.Status.PAIRED
    )

    # ukončil členství
    p3 = person_factory()
    team_membership_factory(
        person=p3, team=teams_set["cf"], ended_at=date(2020, 12, 24)
    )
    team_membership_factory(
        person=p3, team=teams_set["kf_b"], ended_at=date(2020, 12, 24)
    )
    payment_factory(
        person=p3, amount=10000, date=date(2020, 11, 15), status=Payment.Status.PAIRED
    )

    result = set(
        Team.objects.filter(type=Team.Type.KF)
        .annotate(
            payments_2020=payments_sum(2020),
            payments_2021=payments_sum(2021),
        )
        .values_list("name", "payments_2020", "payments_2021")
    )
    assert result == {("KF A", 1200, 200), ("KF B", 10000, 1000)}
