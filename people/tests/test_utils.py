import pytest

from ..utils import make_name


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


def test_make_name__with_degree_after_name():
    assert make_name(["Teddy", "Bear"], "CSc.") == "Teddy Bear, CSc."
