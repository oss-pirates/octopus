import pytest
from faker import Faker

from ..config import MembershipCondition
from ..derived_groups import (
    clean_derived_groups_memberships,
    create_derived_groups,
    create_derived_groups_memberships,
)
from ..models import Group, GroupMembership, Team, TeamMembership

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def group_configs(group_config_factory):
    gc1 = group_config_factory(
        team_type=Team.Type.KF,
        shortcut_part="clenove",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    gc2 = group_config_factory(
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
    gc3 = group_config_factory(
        team_type=Team.Type.KF,
        shortcut_part="bez-hostujicich",
        name_format="{team_name} bez hostujících",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.MEMBER,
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
    gc4 = group_config_factory(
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
                type=Team.Type.KF,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict(),
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.GUEST_MEMBER,
                is_suspended=False,
            ).to_dict(),
        ],
    )
    gc5 = group_config_factory(
        team_type=Team.Type.KS,
        shortcut_part="clenove-regp",
        name_format="{team_name} členové a RegP",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.KF,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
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
    return [gc1, gc2, gc3, gc4, gc5]


@pytest.fixture
def teams_alternative(team_factory):
    """
    root
    +---l1_a
    |   +---l2_h
    |   |   +---l3_s
    |   |   `---l3_t
    |   `---l2_i
    |       `---l3_u
    +---l1_b
    |   `---l2_j
    |       `---l3_v
    `---l1_c
        `---l2_k
            `---l3_w
    """
    root = team_factory(type=Team.Type.PARTY, name="Root", shortcut_part="root")
    l1_a = team_factory(
        type=Team.Type.TEAM, parent=root, name="L1 A", shortcut_part="l1-a"
    )
    l1_b = team_factory(
        type=Team.Type.TEAM, parent=root, name="L1 B", shortcut_part="l1-b"
    )
    l1_c = team_factory(
        type=Team.Type.TEAM, parent=root, name="L1 C", shortcut_part="l1-c"
    )
    l2_h = team_factory(
        type=Team.Type.TEAM, parent=l1_a, name="L2 H", shortcut_part="l2-h"
    )
    l2_i = team_factory(
        type=Team.Type.TEAM, parent=l1_a, name="L2 I", shortcut_part="l2-i"
    )
    l2_j = team_factory(
        type=Team.Type.TEAM, parent=l1_b, name="L2 J", shortcut_part="l2-j"
    )
    l2_k = team_factory(
        type=Team.Type.TEAM, parent=l1_c, name="L2 K", shortcut_part="l2-k"
    )
    l3_s = team_factory(
        type=Team.Type.TEAM, parent=l2_h, name="L3 S", shortcut_part="l3-s"
    )
    l3_t = team_factory(
        type=Team.Type.TEAM, parent=l2_h, name="L3 T", shortcut_part="l3-t"
    )
    l3_u = team_factory(
        type=Team.Type.TEAM, parent=l2_i, name="L3 U", shortcut_part="l3-u"
    )
    l3_v = team_factory(
        type=Team.Type.TEAM, parent=l2_j, name="L3 V", shortcut_part="l3-v"
    )
    l3_w = team_factory(
        type=Team.Type.TEAM, parent=l2_k, name="L3 W", shortcut_part="l3-w"
    )
    return {
        "root": root,
        "l1_a": l1_a,
        "l1_b": l1_b,
        "l1_c": l1_c,
        "l2_h": l2_h,
        "l2_i": l2_i,
        "l2_j": l2_j,
        "l2_k": l2_k,
        "l3_s": l3_s,
        "l3_t": l3_t,
        "l3_u": l3_u,
        "l3_v": l3_v,
        "l3_w": l3_w,
    }


@pytest.fixture
def group_configs_alternative(teams_alternative, group_config_factory):
    gc1 = group_config_factory(
        team_type=Team.Type.TEAM,
        shortcut_part="all",
        name_format="{team_name} all",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.TEAM,
                shortcut=shortcut,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict()
            for shortcut in (
                "l1-a",
                "l1-b",
                "l2-h",
                "l2-i",
                "l2-j",
                "l3-s",
                "l3-t",
                "l3-u",
                "l3-v",
            )
        ],
    )
    gc2 = group_config_factory(
        team_type=None,
        team=teams_alternative["l1_b"],
        shortcut_part="family-b",
        name_format="Family B",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.TEAM,
                shortcut=shortcut,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict()
            for shortcut in (
                "l1-b",
                "l2-j",
                "l3-v",
            )
        ],
    )
    gc3 = group_config_factory(
        team_type=None,
        team=teams_alternative["l2_j"],
        shortcut_part="family-j",
        name_format="Family J",
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.TEAM,
                shortcut=shortcut,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict()
            for shortcut in (
                "l2-j",
                "l3-v",
            )
        ],
    )
    gc4 = group_config_factory(
        team_type=Team.Type.TEAM,
        shortcut_part="shallow",
        name_format="{team_name} shallow",
        is_shallow=True,
        bound_roles_json=[
            MembershipCondition(
                type=Team.Type.TEAM,
                shortcut=shortcut,
                role=TeamMembership.Role.MEMBER,
                is_suspended=False,
            ).to_dict()
            for shortcut in (
                "l1-c",
                "l2-k",
                "l3-w",
            )
        ],
    )
    return (gc1, gc2, gc3, gc4)


def test_create_derived_groups__precondition__match(
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        team=teams_extra["kf_a"], role=TeamMembership.Role.GUEST_MEMBER
    )

    create_derived_groups(tm, group_configs)

    assert Group.objects.filter(shortcut="ksa_kf_hostujici").exists()
    assert Group.objects.filter(shortcut="ksa_kf_bez-hostujicich").exists()


def test_create_derived_groups__precondition__no_match(
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm, group_configs)

    assert not Group.objects.filter(shortcut="ksa_kf_hostujici").exists()
    assert not Group.objects.filter(shortcut="ksa_kf_bez-hostujicich").exists()


def test_create_derived_groups__bound(
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm, group_configs)

    assert Group.objects.filter(shortcut="ksa_kf_clenove").exists()
    assert Group.objects.filter(shortcut="ksa_clenove-regp").exists()


def test_create_derived_groups__sibling_precondition_match(
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm, group_configs)

    assert Group.objects.filter(shortcut="ksa_regp").exists()


def test_create_derived_groups__siblings_member(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l3_s"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l3-s_all").exists()
    assert not Group.objects.filter(shortcut="pir_l3-t_all").exists()

    tm2 = team_membership_factory(
        team=teams_alternative["l3_t"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm2, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l3-s_all").exists()
    assert Group.objects.filter(shortcut="pir_l3-t_all").exists()


def test_create_derived_groups__siblings_member__reversed(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l3_t"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert not Group.objects.filter(shortcut="pir_l3-s_all").exists()
    assert Group.objects.filter(shortcut="pir_l3-t_all").exists()

    tm2 = team_membership_factory(
        team=teams_alternative["l3_s"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm2, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l3-s_all").exists()
    assert Group.objects.filter(shortcut="pir_l3-t_all").exists()


def test_create_derived_groups__parent_child_member(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l1_a"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l1-a_all").exists()
    assert not Group.objects.filter(shortcut="pir_l2-h_all").exists()

    tm2 = team_membership_factory(
        team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm2, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l1-a_all").exists()
    assert Group.objects.filter(shortcut="pir_l2-h_all").exists()


def test_create_derived_groups__child_member(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l1-a_all").exists()
    assert Group.objects.filter(shortcut="pir_l2-h_all").exists()


def test_create_derived_groups__child_member__shallow(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l2_k"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l2-k_shallow").exists()
    assert Group.objects.count() == 1


def test_create_derived_groups__family_b(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l1_b"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l1-b_all").exists()
    assert Group.objects.filter(shortcut="pir_l1-b_family-b").exists()
    assert not Group.objects.filter(shortcut="pir_l2-j_family-j").exists()
    assert Group.objects.count() == 2


def test_create_derived_groups__family_b_j(
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        team=teams_alternative["l2_j"], role=TeamMembership.Role.MEMBER
    )

    create_derived_groups(tm1, group_configs_alternative)

    assert Group.objects.filter(shortcut="pir_l1-b_all").exists()
    assert Group.objects.filter(shortcut="pir_l2-j_all").exists()
    assert Group.objects.filter(shortcut="pir_l1-b_family-b").exists()
    assert Group.objects.filter(shortcut="pir_l2-j_family-j").exists()
    assert Group.objects.count() == 4


def test_create_derived_groups_memberships(
    person,
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm, group_configs)

    create_derived_groups_memberships(tm, Group.objects.all())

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


def test_clean_derived_groups_memberships(
    person,
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm, group_configs)

    create_derived_groups_memberships(tm, Group.objects.all())

    assert GroupMembership.objects.count() == 2

    tm.ended_at = fake.past_date()
    tm.save()

    clean_derived_groups_memberships(tm)

    assert GroupMembership.objects.count() == 0


def test_create_derived_groups_memberships__colliding_conditions(
    person,
    teams_set,
    group_config_factory,
    team_membership_factory,
):
    group_configs = [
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
    ]
    tm1 = team_membership_factory(
        person=person, team=teams_set["pks_a"], role=TeamMembership.Role.HEAD
    )
    create_derived_groups(tm1, group_configs)

    create_derived_groups_memberships(tm1, Group.objects.all())

    tm2 = team_membership_factory(
        person=person, team=teams_set["pms_a"], role=TeamMembership.Role.DEPUTY_1
    )
    create_derived_groups(tm2, group_configs)

    create_derived_groups_memberships(tm2, Group.objects.all())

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

    clean_derived_groups_memberships(tm1)
    create_derived_groups_memberships(tm1, Group.objects.all())
    create_derived_groups_memberships(tm2, Group.objects.all())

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


def test_clean_derived_groups_memberships__suspension(
    person,
    teams_extra,
    group_configs,
    team_membership_factory,
):
    tm = team_membership_factory(
        person=person, team=teams_extra["kf_a"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm, group_configs)

    create_derived_groups_memberships(tm, Group.objects.all())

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

    clean_derived_groups_memberships(tm)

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


def test_create_derived_groups_memberships__siblings_member(
    person,
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        person=person, team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm1, group_configs_alternative)

    create_derived_groups_memberships(tm1, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_h"],
        group__shortcut="pir_l2-h_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.count() == 2

    tm2 = team_membership_factory(
        person=person, team=teams_alternative["l2_i"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm2, group_configs_alternative)

    create_derived_groups_memberships(tm2, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_h"],
        group__shortcut="pir_l2-h_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_i"],
        group__shortcut="pir_l2-i_all",
        is_auto=True,
        team_membership=tm2,
    ).exists()
    assert GroupMembership.objects.count() == 3


def test_create_derived_groups_memberships__parent_child_member(
    person,
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    tm1 = team_membership_factory(
        person=person, team=teams_alternative["l1_a"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm1, group_configs_alternative)

    create_derived_groups_memberships(tm1, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.count() == 1

    tm2 = team_membership_factory(
        person=person, team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm2, group_configs_alternative)

    create_derived_groups_memberships(tm2, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm1,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_h"],
        group__shortcut="pir_l2-h_all",
        is_auto=True,
        team_membership=tm2,
    ).exists()
    assert GroupMembership.objects.count() == 2


def test_create_derived_groups_memberships__child_member__shallow(
    person_factory,
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    person = person_factory()
    p2 = person_factory()

    tm1 = team_membership_factory(
        person=p2, team=teams_alternative["l1_c"], role=TeamMembership.Role.MEMBER
    )
    tm2 = team_membership_factory(
        person=p2, team=teams_alternative["l2_k"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm1, group_configs_alternative)
    create_derived_groups(tm2, group_configs_alternative)
    assert Group.objects.count() == 2
    assert GroupMembership.objects.count() == 0

    tm3 = team_membership_factory(
        person=person, team=teams_alternative["l2_k"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups_memberships(tm3, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_k"],
        group__shortcut="pir_l2-k_shallow",
        is_auto=True,
        team_membership=tm3,
    ).exists()
    assert GroupMembership.objects.count() == 1


def test_create_derived_groups_memberships__child_member(
    person_factory,
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    person = person_factory()
    p2 = person_factory()

    tm1 = team_membership_factory(
        person=p2, team=teams_alternative["l1_a"], role=TeamMembership.Role.MEMBER
    )
    tm2 = team_membership_factory(
        person=p2, team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm1, group_configs_alternative)
    create_derived_groups(tm2, group_configs_alternative)
    assert Group.objects.count() == 2
    assert GroupMembership.objects.count() == 0

    tm3 = team_membership_factory(
        person=person, team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups_memberships(tm3, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm3,
    ).exists()
    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l2_h"],
        group__shortcut="pir_l2-h_all",
        is_auto=True,
        team_membership=tm3,
    ).exists()
    assert GroupMembership.objects.count() == 2


def test_create_derived_groups_memberships__parent_member(
    person_factory,
    teams_alternative,
    group_configs_alternative,
    team_membership_factory,
):
    person = person_factory()
    p2 = person_factory()

    tm1 = team_membership_factory(
        person=p2, team=teams_alternative["l1_a"], role=TeamMembership.Role.MEMBER
    )
    tm2 = team_membership_factory(
        person=p2, team=teams_alternative["l2_h"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups(tm1, group_configs_alternative)
    create_derived_groups(tm2, group_configs_alternative)
    assert Group.objects.count() == 2
    assert GroupMembership.objects.count() == 0

    tm3 = team_membership_factory(
        person=person, team=teams_alternative["l1_a"], role=TeamMembership.Role.MEMBER
    )
    create_derived_groups_memberships(tm3, Group.objects.all())

    assert GroupMembership.objects.filter(
        person=person,
        group__team=teams_alternative["l1_a"],
        group__shortcut="pir_l1-a_all",
        is_auto=True,
        team_membership=tm3,
    ).exists()
    assert GroupMembership.objects.count() == 1
