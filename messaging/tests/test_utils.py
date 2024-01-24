import pytest

from ..utils import calc_ratio, cleanup_phone, format_sms_costs, phone_is_valid


@pytest.mark.parametrize(
    "costs, expected", [(0, "0,00"), (2300, "23,00"), (1450, "14,50")]
)
def test_format_sms_costs(costs, expected):
    assert format_sms_costs(costs) == expected


@pytest.mark.parametrize(
    "phone, expected",
    [
        ("+420123456789", "+420123456789"),
        ("00420123450042", "+420123450042"),
        ("123456789", "+420123456789"),
        ("123 456 789", "+420123456789"),
        ("+420 123 456 789", "+420123456789"),
    ],
)
def test_cleanup_phone(phone, expected):
    assert cleanup_phone(phone) == expected


@pytest.mark.parametrize(
    "phone, expected",
    [
        ("+420123456789", True),
        ("00420123450042", False),
        ("123456789", False),
        ("123 456 789", False),
        ("+420 123 456 789", False),
        ("+42012345678", False),
        ("+4201234567890", False),
    ],
)
def test_phone_is_valid(phone, expected):
    assert phone_is_valid(phone) == expected


@pytest.mark.parametrize(
    "count, total, expected",
    [
        (0, 100, 0),
        (57, 100, 57),
        (13, 13, 100),
        (25, 0, 0),
    ],
)
def test_calc_ratio(count, total, expected):
    assert calc_ratio(count, total) == expected
