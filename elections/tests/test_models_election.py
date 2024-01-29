import pytest

pytestmark = pytest.mark.django_db


def test_save__is_not_actual__freeze_candidates_list(election, candidates_list_factory):
    cl = candidates_list_factory(is_frozen=False, election=election)
    election.is_actual = False
    election.save()
    cl.refresh_from_db()
    assert cl.is_frozen is True


def test_save__is_actual__dont_freeze_candidates_list(
    election, candidates_list_factory
):
    cl = candidates_list_factory(is_frozen=False, election=election)
    election.is_actual = True
    election.save()
    cl.refresh_from_db()
    assert cl.is_frozen is False
