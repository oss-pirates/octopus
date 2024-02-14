"""
Tests of model organization.TeamMembership
"""

from datetime import date
from functools import partial

import pytest
from faker import Faker

from people.models import Person

from ..config import MembershipCondition
from ..models import Group, GroupMembership, Team, TeamMembership

pytestmark = pytest.mark.django_db

fake = Faker()

D = partial(date, 2000, 1)


@pytest.fixture
def automock_team_membership_process_auto_groups():
    pass


@pytest.fixture
def automock_team_membership_reset_user_auth_groups():
    pass


@pytest.fixture
def automock_team_membership_refresh_mailtrain_shares():
    pass


@pytest.fixture
def group_configs(group_config_factory):
    group_config_factory(
        team_type=Team.Type.KF,
        shortcut_part="clenove",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF, role=TeamMembership.Role.MEMBER, is_suspended=False
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    group_config_factory(
        team_type=Team.Type.KF,
        shortcut_part="hostujici",
        name_format="{team_name} hostující",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
        precondition_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    group_config_factory(
        team_type=Team.Type.KF,
        shortcut_part="bez-hostujicich",
        name_format="{team_name} bez hostujících",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF, role=TeamMembership.Role.MEMBER, is_suspended=False
            ).to_dict(),
        ],
        precondition_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    group_config_factory(
        team_type=Team.Type.KS_REGP,
        shortcut_part="",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KS_REGP,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
        precondition_roles_json=[
            MembershipCondition(
                type=Team.Type.KS_REGP,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF, role=TeamMembership.Role.MEMBER, is_suspended=False
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    group_config_factory(
        team_type=Team.Type.KS,
        shortcut_part="clenove-regp",
        name_format="{team_name} členové a RegP",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF, role=TeamMembership.Role.MEMBER, is_suspended=False
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KS_REGP,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )


@pytest.mark.parametrize(
    "team, role",
    [
        # namátkový check několika variant
        ("cf", TeamMembership.Role.MEMBER),
        ("pks_a", TeamMembership.Role.HEAD),
        ("pks_a", TeamMembership.Role.DEPUTY_4),
        ("kf_b", TeamMembership.Role.MEMBER),
        ("kf_b", TeamMembership.Role.GUEST_MEMBER),
    ],
)
def test_available_roles(teams_set, team_membership_factory, team, role):
    try:
        team_membership_factory(team=teams_set[team], role=role)
    except ValueError:
        pytest.fail("Unexpected ValueError for TeamMembership save.")


@pytest.mark.parametrize(
    "team, role",
    [
        # namátkový check několika variant
        ("party", TeamMembership.Role.MEMBER),
        ("cf", TeamMembership.Role.GUEST_MEMBER),
        ("kf_a", TeamMembership.Role.CF_REPRESENTATIVE),
        ("kf_a", TeamMembership.Role.ASSISTANT),
        ("ks_b", TeamMembership.Role.MEMBER),
        ("ms_b", TeamMembership.Role.MEMBER),
    ],
)
def test_wrong_roles(teams_set, team_membership_factory, team, role):
    with pytest.raises(ValueError):
        team_membership_factory(team=teams_set[team], role=role)


@pytest.mark.parametrize(
    "started_at, ended_at",
    [
        (None, None),
        (D(1), None),
        (None, D(3)),
        (D(1), D(6)),
        (D(9), D(9)),
    ],
)
def test_correct_start_end(team_membership_factory, started_at, ended_at):
    try:
        team_membership_factory(started_at=started_at, ended_at=ended_at)
    except:
        pytest.fail()


def test_wrong_start_end(team_membership_factory):
    with pytest.raises(ValueError):
        team_membership_factory(
            started_at=date(2000, 1, 1), ended_at=date(1999, 12, 31)
        )


def test_order_by_role_order(team_membership_factory, teams_set):
    team = teams_set["pks_a"]
    tm1 = team_membership_factory(team=team, role=TeamMembership.Role.DEPUTY_2)
    tm2 = team_membership_factory(team=team, role=TeamMembership.Role.DEPUTY_1)
    tm3 = team_membership_factory(team=team, role=TeamMembership.Role.ASSISTANT)
    tm4 = team_membership_factory(team=team, role=TeamMembership.Role.HEAD)
    tm5 = team_membership_factory(team=team, role=TeamMembership.Role.DEPUTY_3)
    tm6 = team_membership_factory(team=team, role=TeamMembership.Role.DEPUTY_4)
    expected = [tm4, tm2, tm1, tm5, tm6, tm3]
    assert list(TeamMembership.objects.all().order_by("role_order")) == expected


@pytest.mark.freeze_time("2000-01-20")
@pytest.mark.parametrize(
    "started_at, ended_at, expected",
    [
        (None, None, True),
        (D(19), None, True),
        (D(20), None, True),
        (D(21), None, False),
        (None, D(21), True),
        (None, D(20), True),
        (None, D(19), False),
        (D(19), D(21), True),
        (D(20), D(20), True),
        (D(15), D(19), False),
        (D(21), D(25), False),
    ],
)
def test_is_active(team_membership_factory, started_at, ended_at, expected):
    tm = team_membership_factory(started_at=started_at, ended_at=ended_at)
    assert tm.is_active() == expected


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at, expected",
    [
        (None, None, None, None, True),
        (None, None, D(3), None, True),
        (None, None, None, D(4), True),
        (None, None, D(3), D(4), True),
        (D(1), None, None, None, True),
        (D(1), None, D(3), None, True),
        (D(1), None, None, D(4), True),
        (D(1), None, D(3), D(4), True),
        (None, D(9), None, None, True),
        (None, D(9), D(3), None, True),
        (None, D(9), None, D(4), True),
        (None, D(9), D(3), D(4), True),
        (D(1), D(9), D(3), D(4), True),
        (D(3), D(4), D(1), D(9), True),
        (D(3), D(4), None, None, True),
        (D(3), D(4), D(1), None, True),
        (D(3), D(4), None, D(9), True),
        (D(5), None, None, D(4), False),
        (D(5), None, D(3), D(4), False),
        (None, D(2), D(3), None, False),
        (None, D(2), D(3), D(4), False),
        (D(1), D(2), D(3), None, False),
        (D(1), D(2), D(3), D(4), False),
        (D(3), D(4), None, D(2), False),
        (D(3), D(4), D(1), D(2), False),
    ],
)
def test_has_collision(
    person,
    team,
    team_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
    expected,
):
    tm = team_membership_factory(
        person=person,
        team=team,
        role=TeamMembership.Role.MEMBER,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = TeamMembership.has_collision(
        team, person, TeamMembership.Role.MEMBER, started_at, ended_at
    )
    assert result == expected

    result_excluded = TeamMembership.has_collision(
        team, person, TeamMembership.Role.MEMBER, started_at, ended_at, exclude_id=tm.id
    )
    assert result_excluded is False


@pytest.mark.parametrize(
    "ex_started_at, ex_ended_at, started_at, ended_at",
    [
        (None, None, None, None),
        (D(3), None, D(3), None),
        (None, D(6), None, D(6)),
        (D(3), D(6), D(3), None),
        (D(3), D(6), None, D(6)),
        (D(3), D(6), D(3), D(6)),
        (D(3), D(6), D(1), D(6)),
        (D(3), D(6), D(3), D(9)),
        (D(1), D(6), D(3), D(6)),
        (D(3), D(9), D(3), D(6)),
    ],
)
def test_has_collision__edge_cases(
    person,
    team,
    team_membership_factory,
    ex_started_at,
    ex_ended_at,
    started_at,
    ended_at,
):
    tm = team_membership_factory(
        person=person,
        team=team,
        role=TeamMembership.Role.MEMBER,
        started_at=ex_started_at,
        ended_at=ex_ended_at,
    )

    result = TeamMembership.has_collision(
        team, person, TeamMembership.Role.MEMBER, started_at, ended_at
    )
    assert result is True

    result_excluded = TeamMembership.has_collision(
        team, person, TeamMembership.Role.MEMBER, started_at, ended_at, exclude_id=tm.id
    )
    assert result_excluded is False


def test_save__reset_user_auth_groups(
    user,
    mocker,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    m_reset = mocker.patch("users.utils.reset_user_auth_groups")
    team_membership_factory(person=user.person)
    m_reset.assert_called_once_with(user)


def test_save__reset_user_auth_groups__no_user(
    person,
    mocker,
    team_membership_factory,
    automock_team_membership_reset_user_auth_groups,
):
    m_reset = mocker.patch("users.utils.reset_user_auth_groups")
    team_membership_factory(person=person)
    m_reset.assert_not_called()


@pytest.mark.parametrize(
    "team_name, role, is_suspended, expected",
    [
        (
            "kf_a",
            TeamMembership.Role.MEMBER,
            False,
            MembershipCondition(
                type=Team.Type.KF,
                shortcut="KSA-KF",
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ),
        ),
        (
            "mf_b",
            TeamMembership.Role.GUEST_MEMBER,
            True,
            MembershipCondition(
                type=Team.Type.MF,
                shortcut="KSB-MSB-MF",
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=True,
            ),
        ),
        (
            "pks_a",
            TeamMembership.Role.DEPUTY_1,
            False,
            MembershipCondition(
                type=Team.Type.PKS,
                shortcut="KSA-PKS",
                role=TeamMembership.Role.DEPUTY_1,
            ),
        ),
        (
            "pms_b",
            TeamMembership.Role.HEAD,
            True,
            MembershipCondition(
                type=Team.Type.PMS,
                shortcut="KSB-MSB-PMS",
                role=TeamMembership.Role.HEAD,
            ),
        ),
    ],
)
def test_membership_condition(
    teams_set, team_membership_factory, team_name, role, is_suspended, expected
):
    team = teams_set[team_name]
    tm = team_membership_factory(team=team, role=role, is_suspended=is_suspended)
    assert tm.membership_condition() == expected


def test_save__create_auto_groups__precondition__match(
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    team_membership_factory(
        team=teams_extra["kf_a"], role=TeamMembership.Role.GUEST_MEMBER
    )
    assert Group.objects.filter(shortcut="ksa_kf_hostujici").exists()
    assert Group.objects.filter(shortcut="ksa_kf_bez-hostujicich").exists()


def test_save__create_auto_groups__precondition__no_match(
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    team_membership_factory(team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER)
    assert not Group.objects.filter(shortcut="ksa_kf_hostujici").exists()
    assert not Group.objects.filter(shortcut="ksa_kf_bez-hostujicich").exists()


def test_save__create_auto_groups__bound(
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    team_membership_factory(team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER)
    assert Group.objects.filter(shortcut="ksa_kf_clenove").exists()
    assert Group.objects.filter(shortcut="ksa_clenove-regp").exists()


def test_save__create_auto_groups__sibling_precondition_match(
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    team_membership_factory(team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER)
    assert Group.objects.filter(shortcut="ksa_regp").exists()


def test_save__update_auto_group_memberships__create(
    person,
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["kf_a"],
        group__shortcut="ksa_kf_clenove",
        is_auto=True,
        team_membership=tm,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["ks_a"],
        group__shortcut="ksa_clenove-regp",
        is_auto=True,
        team_membership=tm,
    ).exists()
    assert GroupMembership.objects.count() == 2


def test_save__update_auto_group_memberships__remove(
    person,
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    tm.ended_at = fake.past_date()
    tm.save()
    assert GroupMembership.objects.count() == 0


def test_save__update_auto_group_memberships__colliding_conditions(
    person,
    teams_set,
    team_membership_factory,
    group_config_factory,
    automock_team_membership_process_auto_groups,
):
    group_config_factory(
        team_type=Team.Type.PARTY,
        shortcut_part="clenove-pos",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.PKS, role=TeamMembership.Role.HEAD
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.PKS, role=TeamMembership.Role.DEPUTY_1
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.PMS, role=TeamMembership.Role.HEAD
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.PMS, role=TeamMembership.Role.DEPUTY_1
            ).to_dict(),
        ],
    )
    tm1 = team_membership_factory(
        person=person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    tm2 = team_membership_factory(
        person=person, team=teams_set["pms_a"], role=TeamMembership.Role.DEPUTY_1
    )
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_set["party"],
        group__shortcut="pir_clenove-pos",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert not GroupMembership.objects.filter(
        person=person,
        group__team=teams_set["party"],
        group__shortcut="pir_clenove-pos",
        is_auto=True,
        team_membership=tm2,
    ).exists()

    tm1.ended_at = fake.past_date()
    tm1.save()

    assert not GroupMembership.objects.filter(
        person=person,
        group__team=teams_set["party"],
        group__shortcut="pir_clenove-pos",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_set["party"],
        group__shortcut="pir_clenove-pos",
        is_auto=True,
        team_membership=tm2,
    ).exists()


def test_save__update_auto_group_memberships__suspension(
    person,
    teams_extra,
    team_membership_factory,
    group_configs,
    automock_team_membership_process_auto_groups,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["kf_a"],
        group__shortcut="ksa_kf_clenove",
        is_auto=True,
        team_membership=tm,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["ks_a"],
        group__shortcut="ksa_clenove-regp",
        is_auto=True,
        team_membership=tm,
    ).exists()
    assert GroupMembership.objects.count() == 2

    tm.is_suspended = True
    tm.save()

    assert not GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["kf_a"],
        group__shortcut="ksa_kf_clenove",
        is_auto=True,
        team_membership=tm,
    ).exists()
    assert not GroupMembership.objects.filter(
        person=person,
        group__team=teams_extra["ks_a"],
        group__shortcut="ksa_clenove-regp",
        is_auto=True,
        team_membership=tm,
    ).exists()


def test_save__refresh_mailtrain_shares(
    person,
    mocker,
    team_membership_factory,
    mailtrain_team_share,
    django_capture_on_commit_callbacks,
    automock_team_membership_refresh_mailtrain_shares,
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    with django_capture_on_commit_callbacks(execute=True):
        team_membership_factory(person=person, team=mailtrain_team_share.team)
    m_refresh.delay.assert_called_once_with(person.id)


def test_save__refresh_mailtrain_shares__no_shares(
    person,
    mocker,
    team_membership_factory,
    django_capture_on_commit_callbacks,
    automock_team_membership_refresh_mailtrain_shares,
):
    m_refresh = mocker.patch("sync.tasks.refresh_mailtrain_shares")
    with django_capture_on_commit_callbacks(execute=True):
        team_membership_factory(person=person)
    m_refresh.delay.assert_not_called()


@pytest.mark.parametrize(
    "gender, expected",
    [
        (Person.Gender.MALE, "člen"),
        (Person.Gender.FEMALE, "členka"),
        (Person.Gender.NONBINARY, "člen/ka"),
        (None, "člen/ka"),
    ],
)
def test_get_role_display(gender, expected, team_membership_factory):
    tm = team_membership_factory(person__gender=gender)
    assert tm.get_role_display() == expected
