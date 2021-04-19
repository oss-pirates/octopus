from datetime import date

import pytest

from ..utils import next_year


@pytest.mark.parametrize(
    "input, expected",
    [
        (date(2021, 12, 31), date(2022, 12, 31)),
        (date(1999, 7, 3), date(2000, 7, 3)),
        (date(2020, 1, 1), date(2021, 1, 1)),
    ],
)
def test_next_year(input, expected):
    assert next_year(input) == expected


def test_next_year__last_february():
    assert next_year(date(2020, 2, 29)) == date(2021, 2, 28)
