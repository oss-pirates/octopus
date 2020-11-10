import pytest

from ..utils import contains_in_order


@pytest.mark.parametrize(
    "collection, item_earlier, item_later, expected",
    [
        (["a", "b", "c"], "a", "b", True),
        (["a", "b", "c"], "a", "c", True),
        (["a", "b", "c"], "c", "b", False),
        (["a", "b", "c"], "b", "a", False),
    ],
)
def test_contains_in_order(collection, item_earlier, item_later, expected):
    assert contains_in_order(collection, item_earlier, item_later) == expected
