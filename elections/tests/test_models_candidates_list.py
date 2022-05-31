import pytest

from ..models import Election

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


def test_solo_type_gets_title_from_party(candidates_list, election_party):
    assert candidates_list.title is None
    candidates_list.parties.add(election_party)
    assert candidates_list.title == election_party.name
