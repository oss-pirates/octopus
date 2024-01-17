import pytest

from ..utils import format_sms_costs


@pytest.mark.parametrize(
    "costs, expected", [(0, "0,00"), (2300, "23,00"), (1450, "14,50")]
)
def test_format_sms_costs(costs, expected):
    assert format_sms_costs(costs) == expected
