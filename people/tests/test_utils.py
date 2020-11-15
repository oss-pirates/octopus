import pytest

from ..utils import contains_in_order, make_name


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


@pytest.mark.parametrize(
    "parts, expected",
    [
        (["Lady", "Mary", "Killigrew"], "Lady Mary Killigrew"),
        ([None, "Maria", None, None, "Lindsey", None], "Maria Lindsey"),
        (["Ladgerda"], "Ladgerda"),
        ([None, None], ""),
    ],
)
def test_make_name(parts, expected):
    assert make_name(parts) == expected
