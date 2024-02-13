import pytest
from faker import Faker

pytestmark = pytest.mark.django_db

fake = Faker()


def test_mailtrain_team_share__save__refresh_mailtrain_shares__nobody(
    mailtrain_team_share_factory, mocker, django_capture_on_commit_callbacks
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    with django_capture_on_commit_callbacks(execute=True):
        mailtrain_team_share_factory()
    m_refresh.delay.assert_not_called()


def test_mailtrain_team_share__save__refresh_mailtrain_shares(
    mailtrain_team_share_factory,
    person_factory,
    team,
    team_membership_factory,
    mocker,
    django_capture_on_commit_callbacks,
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    team_membership_factory(person=p1, team=team)
    team_membership_factory(person=p2, team=team, ended_at=fake.past_date())
    team_membership_factory(person=p3, team=team)
    with django_capture_on_commit_callbacks(execute=True) as callbacks:
        mailtrain_team_share_factory(team=team)
    m_refresh.delay.assert_has_calls(
        [
            mocker.call(p1.id, extra_managed_namespaces=None),
            mocker.call(p3.id, extra_managed_namespaces=None),
        ]
    )


def test_mailtrain_team_share__delete__refresh_mailtrain_shares__nobody(
    mailtrain_team_share_factory, mocker, django_capture_on_commit_callbacks
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    with django_capture_on_commit_callbacks(execute=True):
        share = mailtrain_team_share_factory()
    m_refresh.reset_mock()
    with django_capture_on_commit_callbacks(execute=True):
        share.delete()
    m_refresh.delay.assert_not_called()


def test_mailtrain_team_share__delete__refresh_mailtrain_shares(
    mailtrain_team_share_factory,
    person_factory,
    team,
    team_membership_factory,
    mocker,
    django_capture_on_commit_callbacks,
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    p1 = person_factory()
    p2 = person_factory()
    p3 = person_factory()
    team_membership_factory(person=p1, team=team)
    team_membership_factory(person=p2, team=team, ended_at=fake.past_date())
    team_membership_factory(person=p3, team=team)
    with django_capture_on_commit_callbacks(execute=True):
        share = mailtrain_team_share_factory(team=team)
        m_refresh.reset_mock()
        share.delete()
    m_refresh.delay.assert_has_calls(
        [
            mocker.call(p1.id, extra_managed_namespaces=[share.namespace_id]),
            mocker.call(p3.id, extra_managed_namespaces=[share.namespace_id]),
        ]
    )
