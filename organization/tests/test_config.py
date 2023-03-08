import pytest
from django.db.models import Q

from ..config import JSON_ANY, JSON_NO, JSON_YES, MembershipCondition

pytestmark = pytest.mark.django_db


ANY = MembershipCondition.ANY

ROLES_MATCH = [(ANY, ANY), (ANY, "R"), ("R", "R")]
TYPES_MATCH = [(ANY, ANY), (ANY, "T"), ("T", "T")]
SHORTCUTS_MATCH = [(ANY, ANY), (ANY, "S"), ("S", "S")]
SUSPENSIONS_MATCH = [
    (ANY, ANY),
    (True, True),
    (False, False),
    (ANY, True),
    (ANY, False),
]
TYPES_SHORTCUTS_MATCH = [
    ("T", "T", ANY, ANY),
    ("T", "T", ANY, "S"),
    (ANY, ANY, "S", "S"),
    (ANY, "T", "S", "S"),
]


@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("typ1, typ2, sho1, sho2", TYPES_SHORTCUTS_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__equal(rol1, rol2, typ1, typ2, sho1, sho2, sus1, sus2):
    a = MembershipCondition(role=rol1, type=typ1, shortcut=sho1, is_suspended=sus1)
    b = MembershipCondition(role=rol2, type=typ2, shortcut=sho2, is_suspended=sus2)
    assert a == b
    assert b == a


@pytest.mark.parametrize("typ1, typ2, sho1, sho2", TYPES_SHORTCUTS_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__not_equal__role(typ1, typ2, sho1, sho2, sus1, sus2):
    a = MembershipCondition(role="R", type=typ1, shortcut=sho1, is_suspended=sus1)
    b = MembershipCondition(role="x", type=typ2, shortcut=sho2, is_suspended=sus2)
    assert a != b
    assert b != a


@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("sho1, sho2", SHORTCUTS_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__not_equal__type(rol1, rol2, sho1, sho2, sus1, sus2):
    a = MembershipCondition(role=rol1, type="T", shortcut=sho1, is_suspended=sus1)
    b = MembershipCondition(role=rol2, type="x", shortcut=sho2, is_suspended=sus2)
    assert a != b
    assert b != a


@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("typ1, typ2", TYPES_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__not_equal__shortcut(rol1, rol2, typ1, typ2, sus1, sus2):
    a = MembershipCondition(role=rol1, type=typ1, shortcut="S", is_suspended=sus1)
    b = MembershipCondition(role=rol2, type=typ2, shortcut="x", is_suspended=sus2)
    assert a != b
    assert b != a


@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("typ1, typ2, sho1, sho2", TYPES_SHORTCUTS_MATCH)
def test_membership_condition__not_equal__is_suspended(
    rol1, rol2, typ1, typ2, sho1, sho2
):
    a = MembershipCondition(role=rol1, type=typ1, shortcut=sho1, is_suspended=True)
    b = MembershipCondition(role=rol2, type=typ2, shortcut=sho2, is_suspended=False)
    assert a != b
    assert b != a


@pytest.mark.parametrize("is_suspended", [ANY, True, False])
def test_membership_condition__invalid(is_suspended):
    with pytest.raises(ValueError):
        MembershipCondition(is_suspended=is_suspended)


def test_membership_condition__mismatch():
    first = MembershipCondition(role="R", type="T")
    second = MembershipCondition(role="R", shortcut="S")
    with pytest.raises(ValueError):
        assert first == second
    with pytest.raises(ValueError):
        assert second == first


@pytest.mark.parametrize(
    "condition, expected",
    [
        (
            MembershipCondition(role="A"),
            Q(role="A"),
        ),
        (
            MembershipCondition(role="B", type="X"),
            Q(role="B", team__type="X"),
        ),
        (
            MembershipCondition(role="C", shortcut="Y"),
            Q(role="C", team__shortcut__regex="^Y$"),
        ),
        (
            MembershipCondition(role="D", type="T", shortcut="Z"),
            Q(role="D", team__type="T", team__shortcut__regex="^Z$"),
        ),
        (
            MembershipCondition(role="A", is_suspended=False),
            Q(role="A", is_suspended=False),
        ),
        (
            MembershipCondition(role="B", type="X", is_suspended=False),
            Q(role="B", team__type="X", is_suspended=False),
        ),
        (
            MembershipCondition(role="C", shortcut="Y", is_suspended=False),
            Q(role="C", team__shortcut__regex="^Y$", is_suspended=False),
        ),
        (
            MembershipCondition(role="D", type="T", shortcut="Z", is_suspended=False),
            Q(
                role="D",
                team__type="T",
                team__shortcut__regex="^Z$",
                is_suspended=False,
            ),
        ),
        (
            MembershipCondition(role="A", is_suspended=True),
            Q(role="A", is_suspended=True),
        ),
        (
            MembershipCondition(role="B", type="X", is_suspended=True),
            Q(role="B", team__type="X", is_suspended=True),
        ),
        (
            MembershipCondition(role="C", shortcut="Y", is_suspended=True),
            Q(role="C", team__shortcut__regex="^Y$", is_suspended=True),
        ),
        (
            MembershipCondition(role="D", type="T", shortcut="Z", is_suspended=True),
            Q(role="D", team__type="T", team__shortcut__regex="^Z$", is_suspended=True),
        ),
        (
            MembershipCondition(type="X"),
            Q(team__type="X"),
        ),
        (
            MembershipCondition(shortcut="Y"),
            Q(team__shortcut__regex="^Y$"),
        ),
        (
            MembershipCondition(type="T", shortcut="Z"),
            Q(team__type="T", team__shortcut__regex="^Z$"),
        ),
        (
            MembershipCondition(type="X", is_suspended=False),
            Q(team__type="X", is_suspended=False),
        ),
        (
            MembershipCondition(shortcut="Y", is_suspended=False),
            Q(team__shortcut__regex="^Y$", is_suspended=False),
        ),
        (
            MembershipCondition(type="T", shortcut="Z", is_suspended=False),
            Q(team__type="T", team__shortcut__regex="^Z$", is_suspended=False),
        ),
        (
            MembershipCondition(type="X", is_suspended=True),
            Q(team__type="X", is_suspended=True),
        ),
        (
            MembershipCondition(shortcut="Y", is_suspended=True),
            Q(team__shortcut__regex="^Y$", is_suspended=True),
        ),
        (
            MembershipCondition(type="T", shortcut="Z", is_suspended=True),
            Q(team__type="T", team__shortcut__regex="^Z$", is_suspended=True),
        ),
    ],
)
def test_membership_condition__as_q(condition, expected):
    assert condition.as_q() == expected


@pytest.mark.parametrize(
    "data, expected",
    [
        (
            {"role": "R", "type": "T", "shortcut": "S", "is_suspended": JSON_NO},
            MembershipCondition(role="R", type="T", shortcut="S", is_suspended=False),
        ),
        (
            {
                "role": JSON_ANY,
                "type": "T",
                "shortcut": "S",
                "is_suspended": JSON_YES,
            },
            MembershipCondition(role=ANY, type="T", shortcut="S", is_suspended=True),
        ),
        (
            {
                "role": "R",
                "type": JSON_ANY,
                "shortcut": "S",
                "is_suspended": JSON_ANY,
            },
            MembershipCondition(role="R", type=ANY, shortcut="S", is_suspended=ANY),
        ),
        (
            {
                "role": "R",
                "type": "T",
                "shortcut": JSON_ANY,
                "is_suspended": JSON_ANY,
            },
            MembershipCondition(role="R", type="T", shortcut=ANY, is_suspended=ANY),
        ),
        (
            {"role": " R ", "type": " T ", "shortcut": " S ", "is_suspended": " * "},
            MembershipCondition(role="R", type="T", shortcut="S", is_suspended=ANY),
        ),
        (
            {"role": " * ", "type": " * ", "shortcut": " S ", "is_suspended": " * "},
            MembershipCondition(role=ANY, type=ANY, shortcut="S", is_suspended=ANY),
        ),
        (
            {"role": " R ", "type": " T ", "shortcut": " * ", "is_suspended": " * "},
            MembershipCondition(role="R", type="T", shortcut=ANY, is_suspended=ANY),
        ),
    ],
)
def test_membership_condition__from_dict(data, expected):
    condition = MembershipCondition.from_dict(data)
    assert condition == expected
    assert condition.role == expected.role
    assert condition.type == expected.type
    assert condition.shortcut == expected.shortcut
    assert condition.is_suspended == expected.is_suspended


@pytest.mark.parametrize(
    "condition, expected",
    [
        (
            MembershipCondition(role="R", type="T", shortcut="S", is_suspended=False),
            {"role": "R", "type": "T", "shortcut": "S", "is_suspended": JSON_NO},
        ),
        (
            MembershipCondition(role=ANY, type="T", shortcut="S", is_suspended=True),
            {
                "role": JSON_ANY,
                "type": "T",
                "shortcut": "S",
                "is_suspended": JSON_YES,
            },
        ),
        (
            MembershipCondition(role="R", type=ANY, shortcut="S", is_suspended=ANY),
            {
                "role": "R",
                "type": JSON_ANY,
                "shortcut": "S",
                "is_suspended": JSON_ANY,
            },
        ),
        (
            MembershipCondition(role="R", type="T", shortcut=ANY, is_suspended=ANY),
            {
                "role": "R",
                "type": "T",
                "shortcut": JSON_ANY,
                "is_suspended": JSON_ANY,
            },
        ),
    ],
)
def test_membership_condition__to_dict(condition, expected):
    assert condition.to_dict() == expected


@pytest.mark.parametrize(
    "sho1, sho2",
    [
        ("S-.+", ANY),
        (".+-S", ANY),
        (".+-S-.+", ANY),
        ("S-.+", "S-ab"),
        (".+-S", "ab-S"),
        (".+-S-.+", "ab-S-xy"),
    ],
)
@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__regex_shortsuts__equal(
    rol1, rol2, sho1, sho2, sus1, sus2
):
    a = MembershipCondition(role=rol1, type="T", shortcut=sho1, is_suspended=sus1)
    b = MembershipCondition(role=rol2, type="T", shortcut=sho2, is_suspended=sus2)
    assert a == b
    assert b == a


@pytest.mark.parametrize(
    "sho1, sho2",
    [
        ("S-.+", "S-"),
        (".+-S", "-S"),
        (".+-S-.+", "-S-"),
        ("S-.+", "XS-ab"),
        (".+-S", "ab-SX"),
        (".+-S-.+", "ab-S-"),
        (".+-S-.+", "-S-xy"),
    ],
)
@pytest.mark.parametrize("rol1, rol2", ROLES_MATCH)
@pytest.mark.parametrize("sus1, sus2", SUSPENSIONS_MATCH)
def test_membership_condition__regex_shortsuts__not_equal(
    rol1, rol2, sho1, sho2, sus1, sus2
):
    a = MembershipCondition(role=rol1, type="T", shortcut=sho1, is_suspended=sus1)
    b = MembershipCondition(role=rol2, type="T", shortcut=sho2, is_suspended=sus2)
    assert a != b
    assert b != a
