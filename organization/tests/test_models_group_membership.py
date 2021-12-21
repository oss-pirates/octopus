"""
Tests of model organization.GroupMembership
"""

from datetime import date
from functools import partial

import pytest
from faker import Faker

from ..models import Group, GroupMembership

pytestmark = pytest.mark.django_db

fake = Faker()

D = partial(date, 2000, 1)


@pytest.mark.parametrize(
    "started_at, ended_at",
    [
        (None, None),
        (D(1), None),
        (None, D(3)),
        (D(1), D(6)),
        (D(9), D(9)),
    ],
)
def test_correct_start_end(group_membership_factory, started_at, ended_at):
    try:
        group_membership_factory(started_at=started_at, ended_at=ended_at)
    except:
        pytest.fail()


def test_wrong_start_end(group_membership_factory):
    with pytest.raises(ValueError):
        group_membership_factory(
            started_at=date(2000, 1, 1), ended_at=date(1999, 12, 31)
        )


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (D(19), None, True),
        (D(20), None, True),
        (D(21), None, False),
        (None, D(21), True),
        (None, D(20), True),
        (None, D(19), False),
        (D(19), D(21), True),
        (D(20), D(20), True),
        (D(15), D(19), False),
        (D(21), D(25), False),
    ],
)
def test_is_active(group_membership_factory, started_at, ended_at, expected):
    gm = group_membership_factory(started_at=started_at, ended_at=ended_at)
    assert gm.is_active() == expected


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at, expected",
    [
        (None, None, None, None, True),
        (None, None, D(3), None, True),
        (None, None, None, D(4), True),
        (None, None, D(3), D(4), True),
        (D(1), None, None, None, True),
        (D(1), None, D(3), None, True),
        (D(1), None, None, D(4), True),
        (D(1), None, D(3), D(4), True),
        (None, D(9), None, None, True),
        (None, D(9), D(3), None, True),
        (None, D(9), None, D(4), True),
        (None, D(9), D(3), D(4), True),
        (D(1), D(9), D(3), D(4), True),
        (D(3), D(4), D(1), D(9), True),
        (D(3), D(4), None, None, True),
        (D(3), D(4), D(1), None, True),
        (D(3), D(4), None, D(9), True),
        (D(5), None, None, D(4), False),
        (D(5), None, D(3), D(4), False),
        (None, D(2), D(3), None, False),
        (None, D(2), D(3), D(4), False),
        (D(1), D(2), D(3), None, False),
        (D(1), D(2), D(3), D(4), False),
        (D(3), D(4), None, D(2), False),
        (D(3), D(4), D(1), D(2), False),
    ],
)
def test_has_collision(
    person,
    group,
    group_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
    expected,
):
    gm = group_membership_factory(
        person=person,
        group=group,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = GroupMembership.has_collision(group, person, started_at, ended_at)
    assert result == expected

    result_excluded = GroupMembership.has_collision(
        group, person, started_at, ended_at, exclude_id=gm.id
    )
    assert result_excluded is False


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at",
    [
        (None, None, None, None),
        (D(3), None, D(3), None),
        (None, D(6), None, D(6)),
        (D(3), D(6), D(3), None),
        (D(3), D(6), None, D(6)),
        (D(3), D(6), D(3), D(6)),
        (D(3), D(6), D(1), D(6)),
        (D(3), D(6), D(3), D(9)),
        (D(1), D(6), D(3), D(6)),
        (D(3), D(9), D(3), D(6)),
    ],
)
def test_has_collision__edge_cases(
    person,
    group,
    group_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
):
    gm = group_membership_factory(
        person=person,
        group=group,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = GroupMembership.has_collision(group, person, started_at, ended_at)
    assert result is True

    result_excluded = GroupMembership.has_collision(
        group, person, started_at, ended_at, exclude_id=gm.id
    )
    assert result_excluded is False
