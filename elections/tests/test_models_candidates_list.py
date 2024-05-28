import pytest

from ..config import INDEPENDENT_PARTY_SHORTCUT, PIRATES_PARTY_SHORTCUT
from ..models import CandidatesList, Election

pytestmark = pytest.mark.django_db


def test_save__check_extended_head_num(candidates_list_factory):
    with pytest.raises(ValueError):
        candidates_list_factory(elected_num=21, extended_head_num=2)


def test_save__check_substitutes__municipal__too_many_elected(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    with pytest.raises(ValueError):
        candidates_list_factory(election=election, elected_num=8, substitutes_num=2)


def test_save__check_substitutes__municipal__too_many_substitutes(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    with pytest.raises(ValueError):
        candidates_list_factory(election=election, elected_num=7, substitutes_num=3)


def test_save__check_substitutes__municipal__ok(
    election_factory, candidates_list_factory
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    try:
        candidates_list_factory(election=election, elected_num=7, substitutes_num=2)
    except ValueError:
        pytest.fail()


def test_save__freeze_when_is_handed(candidates_list_factory):
    candidates_list = candidates_list_factory(is_handed_in=True)
    assert candidates_list.is_frozen == True


def test_solo_type_gets_title_from_party(candidates_list, election_party):
    assert candidates_list.title is None
    candidates_list.parties.add(election_party)
    assert candidates_list.title == election_party.name


@pytest.mark.parametrize(
    "shortcuts, expected",
    [
        ([PIRATES_PARTY_SHORTCUT, "LEST"], False),
        ([PIRATES_PARTY_SHORTCUT, INDEPENDENT_PARTY_SHORTCUT], True),
    ],
)
def test_is_municipal_coalition_with_independent(
    candidates_list_factory, election_party_factory, shortcuts, expected
):
    candidates_list = candidates_list_factory(type=CandidatesList.Type.COALITION)
    for shortcut in shortcuts:
        candidates_list.parties.add(election_party_factory(shortcut=shortcut))
    assert candidates_list.is_municipal_coalition_with_independent == expected


def test_is_municipal_coalition_with_independent__not_a_coalition(
    candidates_list_factory, election_party_factory
):
    candidates_list = candidates_list_factory(type=CandidatesList.Type.SOLO)
    candidates_list.parties.add(election_party_factory(shortcut=PIRATES_PARTY_SHORTCUT))
    assert candidates_list.is_municipal_coalition_with_independent is False


def test_european_gets_location_from_election(
    candidates_list_factory, election_factory
):
    election = election_factory(type=Election.Type.EUROPEAN)
    candidates_list = candidates_list_factory(election=election)
    assert candidates_list.location == "Evropský parlament"


def test_president_gets_location_from_election(
    candidates_list_factory, election_factory
):
    election = election_factory(type=Election.Type.PRESIDENT)
    candidates_list = candidates_list_factory(election=election)
    assert candidates_list.location == "Prezident republiky"


@pytest.mark.parametrize(
    "elected, substitutes, expected",
    [
        (40, 0, 40),
        (45, 5, 50),
    ],
)
def test_total_num(candidates_list_factory, elected, substitutes, expected):
    candidates_list = candidates_list_factory(
        election__type=Election.Type.REGIONAL,
        elected_num=elected,
        substitutes_num=substitutes,
    )
    assert candidates_list.total_num == expected


@pytest.mark.parametrize(
    "elected, substitutes, expected",
    [
        (49, 0, 8),
        (60, 10, 11),
        (15, 0, 4),
    ],
)
def test_head_num(candidates_list_factory, elected, substitutes, expected):
    candidates_list = candidates_list_factory(
        election__type=Election.Type.REGIONAL,
        elected_num=elected,
        substitutes_num=substitutes,
    )
    assert candidates_list.head_num == expected
