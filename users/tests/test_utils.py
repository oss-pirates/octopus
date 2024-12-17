import pytest
from django.contrib.auth.models import Group as AuthGroup
from faker import Faker

from organization.models import Team, TeamMembership

from ..config import GROUP_NAME_KK, GROUP_NAME_PMS, GROUP_NAME_RV
from ..utils import (
    get_user_admined_team_ids,
    is_team_admin,
    is_this_team_admin,
    reset_user_auth_groups,
)

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def automock_team_membership_reset_user_auth_groups():
    pass


@pytest.fixture
def team_kk(team_factory, teams_set):
    return team_factory(type=Team.Type.KK, shortcut_part="KK", parent=teams_set["cen"])


@pytest.fixture
def team_rv(team_factory):
    return team_factory(type=Team.Type.RV, shortcut_part="RV")


@pytest.fixture
def user_nda(user_factory):
    return user_factory(person__has_nda=True)


def test_reset_user_auth_groups__mising_person(user_factory, caplog, mocker):
    user = user_factory(person=None)
    caplog.clear()
    reset_user_auth_groups(user, mocker.Mock())
    if not caplog.records:
        pytest.fail("Missing expected logging message.")
    for record in caplog.records:
        assert record.levelname == "WARNING"
        msg = f"User without related Person tried to login. SSO ID: {user.sso_id}"
        assert record.message == msg


def test_reset_user_auth_groups__mising_person__clears_staff_flag(user_factory):
    user = user_factory(person=None, is_staff=True)
    reset_user_auth_groups(user)
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_reset_user_auth_groups__no_available_groups(user_nda):
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 0


def test_reset_user_auth_groups__no_available_groups__cleans_staff_flag(user_factory):
    user = user_factory(is_staff=True, person__has_nda=True)
    reset_user_auth_groups(user)
    user.refresh_from_db(fields=["is_staff"])
    assert not user.is_staff


def test_reset_user_auth_groups__sets_staff_flag(
    user_nda, team_kk, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    reset_user_auth_groups(user_nda)
    user_nda.refresh_from_db(fields=["is_staff"])
    assert user_nda.is_staff


def test_reset_user_auth_groups__has_bound_group(
    user_nda, team_kk, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name=GROUP_NAME_KK).exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name=GROUP_NAME_KK).exists()


def test_reset_user_auth_groups__has_bound_group__missing_nda(
    user, team_kk, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    user.available_groups.clear()
    user.groups.clear()
    reset_user_auth_groups(user)
    assert user.available_groups.count() == 0
    assert user.groups.count() == 0


def test_reset_user_auth_groups__has_multiple_bound_groups(
    user_nda, team_kk, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 2
    assert user_nda.available_groups.filter(name=GROUP_NAME_KK).exists()
    assert user_nda.available_groups.filter(name=GROUP_NAME_RV).exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name=GROUP_NAME_KK).exists()


def test_reset_user_auth_groups__has_multiple_bound_groups__missing_nda(
    user, team_kk, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user.available_groups.clear()
    user.groups.clear()
    reset_user_auth_groups(user)
    assert user.available_groups.count() == 1
    assert user.available_groups.filter(name=GROUP_NAME_RV).exists()
    assert user.groups.count() == 1
    assert user.groups.filter(name=GROUP_NAME_RV).exists()


def test_reset_user_auth_groups__ignore_past_membership(
    user_nda, team_kk, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person,
        team=team_rv,
        role=TeamMembership.Role.CF_REPRESENTATIVE,
        ended_at=fake.past_date(),
    )
    user_nda.available_groups.clear()
    user_nda.groups.clear()
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name=GROUP_NAME_KK).exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name=GROUP_NAME_KK).exists()


def test_reset_user_auth_groups__sets_available_groups_and_active_group(
    user_nda, team_kk, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    user_nda.available_groups.set(AuthGroup.objects.all())
    user_nda.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_PMS))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 1
    assert user_nda.available_groups.filter(name=GROUP_NAME_KK).exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name=GROUP_NAME_KK).exists()


def test_reset_user_auth_groups__keep_active_group_if_available(
    user_nda, team_kk, team_rv, team_membership_factory
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    team_membership_factory(
        person=user_nda.person, team=team_rv, role=TeamMembership.Role.CF_REPRESENTATIVE
    )
    user_nda.available_groups.set(AuthGroup.objects.filter(name=GROUP_NAME_RV))
    user_nda.set_active_group(AuthGroup.objects.get(name=GROUP_NAME_RV))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 2
    assert user_nda.available_groups.filter(name=GROUP_NAME_KK).exists()
    assert user_nda.available_groups.filter(name=GROUP_NAME_RV).exists()
    assert user_nda.groups.count() == 1
    assert user_nda.groups.filter(name=GROUP_NAME_RV).exists()


def test_reset_user_auth_groups__clean_if_no_avaliable_groups(user_nda):
    user_nda.available_groups.set(AuthGroup.objects.all())
    user_nda.groups.set(AuthGroup.objects.filter(name=GROUP_NAME_PMS))
    reset_user_auth_groups(user_nda)
    assert user_nda.available_groups.count() == 0
    assert user_nda.groups.count() == 0


def test_reset_user_auth_groups__condition_mismatch(
    user_nda, team_factory, team_membership_factory
):
    # vytvoříme tým TO s `shortcut`
    team_factory(type=Team.Type.DEPARTMENT, shortcut="TO")
    # vytvoříme tým bez `shortcut`
    team = team_factory(type=Team.Type.TEAM, shortcut=None)
    team_membership_factory(
        person=user_nda.person, team=team, role=TeamMembership.Role.MEMBER
    )
    # tohle by mělo padnout na `ValueError` kvůli mixu podmínek pro `type` a `shortcut`:
    #  - MembershipCondition(role='head', type='team', shortcut=None)
    #  - MembershipCondition(role='head', type=None, shortcut='TO')
    # ale je to ošetřeno, tak by to padnout nemělo!
    try:
        reset_user_auth_groups(user_nda)
    except ValueError:
        pytest.fail()
    assert user_nda.available_groups.count() == 0
    assert user_nda.groups.count() == 0


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_team_admin__team(
    user_nda,
    team_type,
    role,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_team_admin(user_nda) is True


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_team_admin__club(
    user_nda,
    team_type,
    role,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_team_admin(user_nda) is True


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
def test_is_team_admin__pks(
    user_nda,
    role,
    teams_set,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(person=user_nda.person, team=teams_set["pks_a"], role=role)
    assert is_team_admin(user_nda) is True


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
def test_is_team_admin__pms(
    user_nda,
    role,
    teams_set,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(person=user_nda.person, team=teams_set["pms_b"], role=role)
    assert is_team_admin(user_nda) is True


def test_is_team_admin__no_role(
    user_nda, automock_team_membership_reset_user_auth_groups
):
    assert is_team_admin(user_nda) is False


def test_is_team_admin__not_active_team_admin_role(
    user_nda,
    team_kk,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    assert is_team_admin(user_nda) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_get_user_admined_team_ids__teams(
    user_nda, team_type, role, team_factory, team_membership_factory
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert get_user_admined_team_ids(user_nda) == {team.id}


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_get_user_admined_team_ids__clubs(
    user_nda, team_type, role, team_factory, team_membership_factory
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert get_user_admined_team_ids(user_nda) == {team.id}


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_get_user_admined_team_ids__teams_with_sub_teams(
    user_nda, team_type, role, team_factory, team_membership_factory
):
    t1 = team_factory(type=team_type)
    t2 = team_factory(type=team_type, parent=t1)
    t3 = team_factory(type=team_type, parent=t1)
    t4 = team_factory(type=team_type)
    t5 = team_factory(type=team_type, parent=t3)
    team_membership_factory(person=user_nda.person, team=t1, role=role)
    assert get_user_admined_team_ids(user_nda) == {t1.id, t2.id, t3.id, t5.id}


@pytest.mark.parametrize(
    "club_type, team_type",
    [
        (Team.Type.CLUB, Team.Type.TEAM),
        (Team.Type.KS_CLUB, Team.Type.KS_TEAM),
        (Team.Type.MS_CLUB, Team.Type.MS_TEAM),
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_get_user_admined_team_ids__clubs_with_sub_teams(
    user_nda, club_type, team_type, role, team_factory, team_membership_factory
):
    club = team_factory(type=club_type)
    t1 = team_factory(type=team_type, parent=club)
    t2 = team_factory(type=team_type, parent=t1)
    t3 = team_factory(type=team_type)
    t4 = team_factory(type=team_type, parent=club)
    t5 = team_factory(type=team_type, parent=t4)
    team_membership_factory(person=user_nda.person, team=club, role=role)
    assert get_user_admined_team_ids(user_nda) == {club.id, t1.id, t2.id, t4.id, t5.id}


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
def test_get_user_admined_team_ids__pks(
    user_nda,
    role,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=teams_extra["pks_a"], role=role
    )
    assert get_user_admined_team_ids(user_nda) == {
        teams_extra["ks_a"].id,
        teams_extra["kf_a"].id,
        teams_extra["pks_a"].id,
        teams_extra["ms_a"].id,
        teams_extra["mf_a"].id,
        teams_extra["pms_a"].id,
        teams_extra["regp_ks_a"].id,
        teams_extra["koks_a"].id,
        teams_extra["team_ks_a"].id,
        teams_extra["ms_a2"].id,
        teams_extra["mf_a2"].id,
        teams_extra["regp_ms_a"].id,
        teams_extra["regp_ms_a2"].id,
        teams_extra["team_ms_a"].id,
        teams_extra["ms_club_a"].id,
        teams_extra["ms_club_ks_a"].id,
    }


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
def test_get_user_admined_team_ids__pms(
    user_nda,
    role,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=teams_extra["pms_a"], role=role
    )
    assert get_user_admined_team_ids(user_nda) == {
        teams_extra["ms_a"].id,
        teams_extra["mf_a"].id,
        teams_extra["pms_a"].id,
        teams_extra["regp_ms_a"].id,
        teams_extra["team_ms_a"].id,
        teams_extra["ms_club_a"].id,
    }


def test_get_user_admined_team_ids__koks(
    user_nda,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    assert get_user_admined_team_ids(user_nda) == {
        teams_extra["ks_a"].id,
        teams_extra["kf_a"].id,
        teams_extra["pks_a"].id,
        teams_extra["ms_a"].id,
        teams_extra["mf_a"].id,
        teams_extra["pms_a"].id,
        teams_extra["regp_ks_a"].id,
        teams_extra["koks_a"].id,
        teams_extra["team_ks_a"].id,
        teams_extra["ms_a2"].id,
        teams_extra["mf_a2"].id,
        teams_extra["regp_ms_a"].id,
        teams_extra["regp_ms_a2"].id,
        teams_extra["team_ms_a"].id,
        teams_extra["ms_club_a"].id,
        teams_extra["ms_club_ks_a"].id,
    }


def test_get_user_admined_team_ids__koks_multi(
    user_nda,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    team_membership_factory(
        person=user_nda.person,
        team=teams_extra["koks_b"],
        role=TeamMembership.Role.MEMBER,
    )
    assert get_user_admined_team_ids(user_nda) == {
        teams_extra["ks_a"].id,
        teams_extra["kf_a"].id,
        teams_extra["pks_a"].id,
        teams_extra["ms_a"].id,
        teams_extra["mf_a"].id,
        teams_extra["pms_a"].id,
        teams_extra["regp_ks_a"].id,
        teams_extra["koks_a"].id,
        teams_extra["team_ks_a"].id,
        teams_extra["ms_a2"].id,
        teams_extra["mf_a2"].id,
        teams_extra["regp_ms_a"].id,
        teams_extra["regp_ms_a2"].id,
        teams_extra["team_ms_a"].id,
        teams_extra["ms_club_a"].id,
        teams_extra["ms_club_ks_a"].id,
        teams_extra["ks_b"].id,
        teams_extra["kf_b"].id,
        teams_extra["pks_b"].id,
        teams_extra["ms_b"].id,
        teams_extra["mf_b"].id,
        teams_extra["pms_b"].id,
        teams_extra["regp_ks_b"].id,
        teams_extra["koks_b"].id,
        teams_extra["team_ks_b"].id,
        teams_extra["regp_ms_b"].id,
        teams_extra["team_ms_b"].id,
        teams_extra["ms_club_b"].id,
    }


def test_is_this_team_admin__no_role(
    user_nda, team, automock_team_membership_reset_user_auth_groups
):
    assert is_this_team_admin(user_nda, team) is False


def test_is_this_team_admin__not_active_team_admin_role(
    user_nda,
    team_kk,
    team,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=team_kk, role=TeamMembership.Role.HEAD
    )
    assert is_this_team_admin(user_nda, team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__team(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, team) is True


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__club(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, team) is True


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.MEMBER,
        TeamMembership.Role.GUEST_MEMBER,
        TeamMembership.Role.CONTRACTOR,
    ],
)
def test_is_this_team_admin__not_team_admin__team(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.MEMBER,
        TeamMembership.Role.GUEST_MEMBER,
        TeamMembership.Role.CONTRACTOR,
    ],
)
def test_is_this_team_admin__not_team_admin__club(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__other_team(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    other_team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, other_team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__other_club(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    other_team = team_factory(type=team_type)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, other_team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__sub_team(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    sub_team = team_factory(type=team_type, parent=team)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, sub_team) is True


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__sub_team_deep(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    sub_team = team_factory(type=team_type, parent=team)
    deep_team = team_factory(type=team_type, parent=sub_team)
    team_membership_factory(person=user_nda.person, team=team, role=role)
    assert is_this_team_admin(user_nda, deep_team) is True


@pytest.mark.parametrize(
    "club_type, team_type",
    [
        (Team.Type.CLUB, Team.Type.TEAM),
        (Team.Type.KS_CLUB, Team.Type.KS_TEAM),
        (Team.Type.MS_CLUB, Team.Type.MS_TEAM),
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__sub_team_under_club(
    club_type,
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    club = team_factory(type=club_type)
    sub_team = team_factory(type=team_type, parent=club)
    team_membership_factory(person=user_nda.person, team=club, role=role)
    assert is_this_team_admin(user_nda, sub_team) is True


@pytest.mark.parametrize(
    "club_type, team_type",
    [
        (Team.Type.CLUB, Team.Type.TEAM),
        (Team.Type.KS_CLUB, Team.Type.KS_TEAM),
        (Team.Type.MS_CLUB, Team.Type.MS_TEAM),
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__team_admin__sub_team_under_club_deep(
    club_type,
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    club = team_factory(type=club_type)
    sub_team = team_factory(type=team_type, parent=club)
    deep_team = team_factory(type=team_type, parent=sub_team)
    team_membership_factory(person=user_nda.person, team=club, role=role)
    assert is_this_team_admin(user_nda, deep_team) is True


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.TEAM,
        Team.Type.KS_TEAM,
        Team.Type.MS_TEAM,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__ex_team_admin__team(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    other_team = team_factory(type=team_type)
    team_membership_factory(
        person=user_nda.person, team=team, role=role, ended_at=fake.past_date()
    )
    team_membership_factory(person=user_nda.person, team=other_team, role=role)
    assert is_this_team_admin(user_nda, team) is False


@pytest.mark.parametrize(
    "team_type",
    [
        Team.Type.CLUB,
        Team.Type.KS_CLUB,
        Team.Type.MS_CLUB,
    ],
)
@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.ASSISTANT,
    ],
)
def test_is_this_team_admin__ex_team_admin__club(
    team_type,
    role,
    user_nda,
    team_factory,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team = team_factory(type=team_type)
    other_team = team_factory(type=team_type)
    team_membership_factory(
        person=user_nda.person, team=team, role=role, ended_at=fake.past_date()
    )
    team_membership_factory(person=user_nda.person, team=other_team, role=role)
    assert is_this_team_admin(user_nda, team) is False


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
@pytest.mark.parametrize(
    "team_name, expected",
    [
        ("team_ks_a", True),
        ("team_ks_b", False),
        ("ms_club_a", True),
        ("ms_club_b", False),
    ],
)
def test_is_this_team_admin__pks(
    user_nda,
    role,
    team_name,
    expected,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=teams_extra["pks_a"], role=role
    )
    assert is_this_team_admin(user_nda, teams_extra[team_name]) is expected


@pytest.mark.parametrize(
    "role",
    [
        TeamMembership.Role.HEAD,
        TeamMembership.Role.DEPUTY_1,
        TeamMembership.Role.DEPUTY_2,
        TeamMembership.Role.DEPUTY_3,
        TeamMembership.Role.DEPUTY_4,
    ],
)
@pytest.mark.parametrize(
    "team_name, expected",
    [
        ("team_ks_a", False),
        ("team_ks_b", False),
        ("ms_club_a", True),
        ("ms_club_b", False),
    ],
)
def test_is_this_team_admin__pms(
    user_nda,
    role,
    team_name,
    expected,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person, team=teams_extra["pms_a"], role=role
    )
    assert is_this_team_admin(user_nda, teams_extra[team_name]) is expected


@pytest.mark.parametrize(
    "team_name, expected",
    [
        ("team_ks_a", True),
        ("team_ks_b", False),
        ("ms_club_a", True),
        ("ms_club_b", False),
    ],
)
def test_is_this_team_admin__koks(
    user_nda,
    team_name,
    expected,
    teams_extra,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    team_membership_factory(
        person=user_nda.person,
        team=teams_extra["koks_a"],
        role=TeamMembership.Role.MEMBER,
    )
    assert is_this_team_admin(user_nda, teams_extra[team_name]) is expected
