import pytest
from faker import Faker

pytestmark = pytest.mark.django_db

fake = Faker()


from ..mailtrain import get_managed_namespaces, get_person_namespaces


@pytest.fixture(autouse=True)
def mailtrain_team_share_side_effects_mock(mocker):
    mocker.patch("sync.tasks.refresh_mailtrain_shares")


def test_get_person_namespaces(
    person, team_membership_factory, mailtrain_team_share_factory
):
    s1 = mailtrain_team_share_factory(namespace_id=60)
    s2 = mailtrain_team_share_factory(namespace_id=22)
    team_membership_factory(person=person, team=s1.team)
    team_membership_factory(person=person, team=s2.team, ended_at=fake.past_date())
    team_membership_factory(person=person)
    assert get_person_namespaces(person) == {60}


def test_get_managed_namespaces(mailtrain_team_share_factory):
    mailtrain_team_share_factory(namespace_id=5)
    mailtrain_team_share_factory(namespace_id=22)
    assert get_managed_namespaces() == {5, 22}
