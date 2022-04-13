import pytest

pytestmark = pytest.mark.django_db

from ..models import ElectionParty


def test_election_party__available(election_party_factory):
    p1 = election_party_factory(is_terminated=False, is_blocked=False)
    p2 = election_party_factory(is_terminated=False, is_blocked=True)
    p3 = election_party_factory(is_terminated=True, is_blocked=False)
    p4 = election_party_factory(is_terminated=True, is_blocked=True)
    p5 = election_party_factory(is_terminated=False, is_blocked=False)
    assert set(ElectionParty.objects.available()) == {p1, p5}
