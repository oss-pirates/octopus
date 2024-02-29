import pytest

from elections.models import Election
from people.models import Person

from ..autogroups import (
    get_candidates_list_group,
    get_district_contact_by_koks_group,
    get_election_group,
    get_party_contact_by_koks_group,
    get_region_contact_by_koks_group,
    make_candidates_list_group_shortcut,
    make_election_group_shortcut,
)
from ..config import (
    CANDIDATES_GROUP_SYSTEM_IDENTIFIER,
    CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
    PIR_CONTACT_BY_KOKS_NAME,
    PIR_CONTACT_BY_KOKS_SHORTCUT,
    PIR_CONTACT_BY_KOKS_TEAM_SHORTCUT,
)
from ..models import Group, GroupMembership, Team

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def automock_refresh_contact_by_koks_groups():
    pass


@pytest.fixture(autouse=True)
def automock_add_candidate_to_candidates_groups():
    pass


@pytest.fixture(autouse=True)
def automock_remove_candidate_from_candidates_groups():
    pass


def test_get_party_contact_by_koks_group__new(teams_set):
    group = get_party_contact_by_koks_group()
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "Osoby lze kontaktovat - zapojení"
    assert group.shortcut == "pir_contact-by-koks"
    assert group.team == teams_set["party"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_party_contact_by_koks_group__exists(teams_set, group_factory):
    group_factory(
        system_identifier=CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name=PIR_CONTACT_BY_KOKS_NAME,
        shortcut=PIR_CONTACT_BY_KOKS_SHORTCUT,
        team=Team.objects.get(shortcut=PIR_CONTACT_BY_KOKS_TEAM_SHORTCUT),
    )
    group = get_party_contact_by_koks_group()
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "Osoby lze kontaktovat - zapojení"
    assert group.shortcut == "pir_contact-by-koks"
    assert group.team == teams_set["party"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_region_contact_by_koks_group__new(teams_set):
    group = get_region_contact_by_koks_group(teams_set["ks_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "KS KSA osoby lze kontaktovat - zapojení"
    assert group.shortcut == "ksa_contact-by-koks"
    assert group.team == teams_set["ks_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_region_contact_by_koks_group__exists(teams_set, group_factory):
    group_factory(
        system_identifier=CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name="KS KSA osoby lze kontaktovat - zapojení",
        shortcut="ksa_contact-by-koks",
        team=teams_set["ks_a"],
    )
    group = get_region_contact_by_koks_group(teams_set["ks_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "KS KSA osoby lze kontaktovat - zapojení"
    assert group.shortcut == "ksa_contact-by-koks"
    assert group.team == teams_set["ks_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_district_contact_by_koks_group__new(teams_set):
    group = get_district_contact_by_koks_group(teams_set["ms_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "MS KSA-MSA osoby lze kontaktovat - zapojení"
    assert group.shortcut == "ksa-msa_contact-by-koks"
    assert group.team == teams_set["ms_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_district_contact_by_koks_group__exists(teams_set, group_factory):
    group_factory(
        system_identifier=CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name="MS KSA-MSA osoby lze kontaktovat - zapojení",
        shortcut="ksa-msa_contact-by-koks",
        team=teams_set["ms_a"],
    )
    group = get_district_contact_by_koks_group(teams_set["ms_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "MS KSA-MSA osoby lze kontaktovat - zapojení"
    assert group.shortcut == "ksa-msa_contact-by-koks"
    assert group.team == teams_set["ms_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


@pytest.mark.parametrize(
    "home_team, expected_groups",
    [
        (
            "ms_a",
            ("pir_contact-by-koks", "ksa_contact-by-koks", "ksa-msa_contact-by-koks"),
        ),
        ("ks_a", ("pir_contact-by-koks", "ksa_contact-by-koks")),
        (None, ("pir_contact-by-koks",)),
    ],
)
def test_refresh_contact_by_koks_groups(
    teams_set, person_factory, home_team, expected_groups
):
    ht = teams_set[home_team] if home_team else None
    person = person_factory(home_team=ht, is_active=True, contact_by_koks=True)
    for shortcut in expected_groups:
        assert GroupMembership.objects.filter(
            person=person, is_auto=True, group__shortcut=shortcut
        ).exists()
    assert GroupMembership.objects.filter(person=person).count() == len(expected_groups)


@pytest.mark.parametrize("home_team", ["ms_a", "ks_a", None])
def test_refresh_contact_by_koks_groups__not_active(
    teams_set, person_factory, home_team
):
    ht = teams_set[home_team] if home_team else None
    person = person_factory(home_team=ht, is_active=False, contact_by_koks=True)
    assert GroupMembership.objects.filter(person=person).count() == 0


@pytest.mark.parametrize("home_team", ["ms_a", "ks_a", None])
def test_refresh_contact_by_koks_groups__no_contact(
    teams_set, person_factory, home_team
):
    ht = teams_set[home_team] if home_team else None
    person = person_factory(home_team=ht, is_active=True, contact_by_koks=False)
    assert GroupMembership.objects.filter(person=person).count() == 0


@pytest.mark.parametrize("home_team", ["ms_a", "ks_a", None])
def test_refresh_contact_by_koks_groups__no_person(
    teams_set, person_factory, home_team
):
    ht = teams_set[home_team] if home_team else None
    person = person_factory(
        home_team=ht,
        is_active=True,
        contact_by_koks=True,
        status=Person.Status.SUPPORTER,
    )
    assert GroupMembership.objects.filter(person=person).count() == 0


def test_refresh_contact_by_koks_groups__clean__not_active(teams_set, person_factory):
    person = person_factory(
        home_team=teams_set["ms_a"], is_active=True, contact_by_koks=True
    )
    assert GroupMembership.objects.filter(person=person).count() == 3
    person.is_active = False
    person.save()
    assert GroupMembership.objects.filter(person=person).count() == 0


def test_refresh_contact_by_koks_groups__clean__no_contact(teams_set, person_factory):
    person = person_factory(
        home_team=teams_set["ms_a"], is_active=True, contact_by_koks=True
    )
    assert GroupMembership.objects.filter(person=person).count() == 3
    person.contact_by_koks = False
    person.save()
    assert GroupMembership.objects.filter(person=person).count() == 0


def test_refresh_contact_by_koks_groups__clean__not_a_person(teams_set, person_factory):
    person = person_factory(
        home_team=teams_set["ms_a"], is_active=True, contact_by_koks=True
    )
    assert GroupMembership.objects.filter(person=person).count() == 3
    person.status = Person.Status.MEMBER
    person.save()
    assert GroupMembership.objects.filter(person=person).count() == 0


@pytest.mark.parametrize(
    "home_team, new_home_team, expected_groups",
    [
        (
            None,
            "ms_a",
            ("pir_contact-by-koks", "ksa_contact-by-koks", "ksa-msa_contact-by-koks"),
        ),
        (
            "ks_a",
            "ms_a",
            ("pir_contact-by-koks", "ksa_contact-by-koks", "ksa-msa_contact-by-koks"),
        ),
        (None, "ks_a", ("pir_contact-by-koks", "ksa_contact-by-koks")),
        ("ms_a", "ks_a", ("pir_contact-by-koks", "ksa_contact-by-koks")),
        ("ks_a", None, ("pir_contact-by-koks",)),
        ("ms_a", None, ("pir_contact-by-koks",)),
    ],
)
def test_refresh_contact_by_koks_groups__home_team_changes(
    teams_set, person_factory, home_team, new_home_team, expected_groups
):
    ht = teams_set[home_team] if home_team else None
    person = person_factory(home_team=ht, is_active=True, contact_by_koks=True)
    person.home_team = teams_set[new_home_team] if new_home_team else None
    person.save()
    for shortcut in expected_groups:
        assert GroupMembership.objects.filter(
            person=person, is_auto=True, group__shortcut=shortcut
        ).exists()
    assert GroupMembership.objects.filter(person=person).count() == len(expected_groups)


@pytest.mark.parametrize(
    "type, year, expected",
    [
        (Election.Type.EUROPEAN, 2024, "pir_candidates_european-2024"),
        (Election.Type.REGIONAL, 2020, "pir_candidates_regional-2020"),
        (Election.Type.PARLIMENT, 2021, "pir_candidates_parliment-2021"),
        (Election.Type.SENATE, 2020, "pir_candidates_senate-2020"),
    ],
)
def test_make_election_group_shortcut(election_factory, type, year, expected):
    election = election_factory(type=type, year=year)
    assert make_election_group_shortcut(election) == expected


@pytest.mark.parametrize(
    "type",
    [Election.Type.MUNICIPAL, Election.Type.PRESIDENT],
)
def test_make_election_group_shortcut__wrong_type(election_factory, type):
    election = election_factory(type=type)
    with pytest.raises(NotImplementedError):
        make_election_group_shortcut(election)


@pytest.mark.parametrize(
    "election_type, election_year, team, expected",
    [
        (Election.Type.EUROPEAN, 2024, None, "pir_candidates_european-2024"),
        (Election.Type.EUROPEAN, 2029, None, "pir_candidates_european-2029"),
        (Election.Type.REGIONAL, 2020, "ks_a", "ksa_candidates_regional-2020"),
        (Election.Type.REGIONAL, 2024, "ks_b", "ksb_candidates_regional-2024"),
        (Election.Type.PARLIMENT, 2021, "ks_a", "ksa_candidates_parliment-2021"),
        (Election.Type.PARLIMENT, 2025, "ks_b", "ksb_candidates_parliment-2025"),
        (Election.Type.SENATE, 2026, "ks_a", "ksa_candidates_senate-2026"),
        (Election.Type.SENATE, 2028, "ks_b", "ksb_candidates_senate-2028"),
    ],
)
def test_make_candidates_list_group_shortcut(
    candidates_list_factory, teams_set, election_type, election_year, team, expected
):
    team = teams_set[team] if team else None
    candidates_list = candidates_list_factory(
        election__type=election_type, election__year=election_year, team=team
    )
    assert make_candidates_list_group_shortcut(candidates_list) == expected


@pytest.mark.parametrize(
    "election_type",
    [Election.Type.MUNICIPAL, Election.Type.PRESIDENT],
)
def test_make_candidates_list_group_shortcut__wrong_election_type(
    candidates_list_factory, election_type
):
    candidates_list = candidates_list_factory(election__type=election_type)
    with pytest.raises(NotImplementedError):
        make_candidates_list_group_shortcut(candidates_list)


@pytest.mark.parametrize(
    "type, year, expected_shortcut, expected_name",
    [
        (
            Election.Type.EUROPEAN,
            2024,
            "pir_candidates_european-2024",
            "Kandidáti Evropský parlament 2024",
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "pir_candidates_regional-2020",
            "Kandidáti Zastupitelstva krajů 2020",
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "pir_candidates_parliment-2025",
            "Kandidáti Poslanecká sněmovna 2025",
        ),
        (
            Election.Type.SENATE,
            2026,
            "pir_candidates_senate-2026",
            "Kandidáti Senát 2026",
        ),
    ],
)
def test_get_election_group__new(
    election_factory, teams_set, type, year, expected_shortcut, expected_name
):
    election = election_factory(type=type, year=year)
    group = get_election_group(election)
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.system_identifier == CANDIDATES_GROUP_SYSTEM_IDENTIFIER
    assert group.shortcut == expected_shortcut
    assert group.name == expected_name
    assert group.team == teams_set["party"]


@pytest.mark.parametrize(
    "type, year, expected_shortcut, expected_name",
    [
        (
            Election.Type.EUROPEAN,
            2024,
            "pir_candidates_european-2024",
            "Kandidáti Evropský parlament 2024",
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "pir_candidates_regional-2020",
            "Kandidáti Zastupitelstva krajů 2020",
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "pir_candidates_parliment-2025",
            "Kandidáti Poslanecká sněmovna 2025",
        ),
        (
            Election.Type.SENATE,
            2026,
            "pir_candidates_senate-2026",
            "Kandidáti Senát 2026",
        ),
    ],
)
def test_get_election_group__already_exists(
    group_factory,
    election_factory,
    teams_set,
    type,
    year,
    expected_shortcut,
    expected_name,
):
    group_factory(
        system_identifier=CANDIDATES_GROUP_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name=expected_name,
        shortcut=expected_shortcut,
        team=teams_set["party"],
    )
    election = election_factory(type=type, year=year)
    group = get_election_group(election)
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.system_identifier == CANDIDATES_GROUP_SYSTEM_IDENTIFIER
    assert group.shortcut == expected_shortcut
    assert group.name == expected_name
    assert group.team == teams_set["party"]


@pytest.mark.parametrize(
    "election_type, election_year, team, expected_shortcut, expected_name",
    [
        (
            Election.Type.EUROPEAN,
            2024,
            None,
            "pir_candidates_european-2024",
            "Kandidáti Evropský parlament 2024",
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "ks_a",
            "ksa_candidates_regional-2020",
            "Kandidáti Zastupitelstva krajů 2020 - KS A",
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "ks_b",
            "ksb_candidates_parliment-2025",
            "Kandidáti Poslanecká sněmovna 2025 - KS B",
        ),
        (
            Election.Type.SENATE,
            2026,
            "ks_a",
            "ksa_candidates_senate-2026",
            "Kandidáti Senát 2026 - KS A",
        ),
    ],
)
def test_get_candidates_list_group__new(
    candidates_list_factory,
    teams_set,
    election_type,
    election_year,
    team,
    expected_shortcut,
    expected_name,
):
    team = teams_set[team] if team else None
    candidates_list = candidates_list_factory(
        election__type=election_type, election__year=election_year, team=team
    )
    group = get_candidates_list_group(candidates_list)
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.system_identifier == CANDIDATES_GROUP_SYSTEM_IDENTIFIER
    assert group.shortcut == expected_shortcut
    assert group.name == expected_name
    assert group.team == team


@pytest.mark.parametrize(
    "election_type, election_year, team, expected_shortcut, expected_name",
    [
        (
            Election.Type.EUROPEAN,
            2024,
            None,
            "pir_candidates_european-2024",
            "Kandidáti Evropský parlament 2024",
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "ks_a",
            "ksa_candidates_regional-2020",
            "Kandidáti Zastupitelstva krajů 2020 - KS A",
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "ks_b",
            "ksb_candidates_parliment-2025",
            "Kandidáti Poslanecká sněmovna 2025 - KS B",
        ),
        (
            Election.Type.SENATE,
            2026,
            "ks_a",
            "ksa_candidates_senate-2026",
            "Kandidáti Senát 2026 - KS A",
        ),
    ],
)
def test_get_candidates_list_group__already_exists(
    group_factory,
    candidates_list_factory,
    teams_set,
    election_type,
    election_year,
    team,
    expected_shortcut,
    expected_name,
):
    team = teams_set[team] if team else None
    group_factory(
        system_identifier=CANDIDATES_GROUP_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name=expected_name,
        shortcut=expected_shortcut,
        team=team,
    )
    candidates_list = candidates_list_factory(
        election__type=election_type, election__year=election_year, team=team
    )
    group = get_candidates_list_group(candidates_list)
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.system_identifier == CANDIDATES_GROUP_SYSTEM_IDENTIFIER
    assert group.shortcut == expected_shortcut
    assert group.name == expected_name
    assert group.team == team


@pytest.mark.parametrize(
    "election_type, election_year, team, expected",
    [
        (Election.Type.EUROPEAN, 2024, None, ("pir_candidates_european-2024",)),
        (
            Election.Type.PARLIMENT,
            2021,
            "ks_a",
            ("pir_candidates_parliment-2021", "ksa_candidates_parliment-2021"),
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "ks_b",
            ("pir_candidates_parliment-2025", "ksb_candidates_parliment-2025"),
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "ks_a",
            ("pir_candidates_regional-2020", "ksa_candidates_regional-2020"),
        ),
        (
            Election.Type.REGIONAL,
            2024,
            "ks_b",
            ("pir_candidates_regional-2024", "ksb_candidates_regional-2024"),
        ),
        (
            Election.Type.SENATE,
            2024,
            "ks_a",
            ("pir_candidates_senate-2024", "ksa_candidates_senate-2024"),
        ),
        (
            Election.Type.SENATE,
            2026,
            "ks_b",
            ("pir_candidates_senate-2026", "ksb_candidates_senate-2026"),
        ),
    ],
)
def test_add_candidate_to_candidates_groups(
    person, candidate_factory, teams_set, election_type, election_year, team, expected
):
    team = teams_set[team] if team else None
    candidate = candidate_factory(
        person=person,
        candidates_list__election__type=election_type,
        candidates_list__election__year=election_year,
        candidates_list__team=team,
    )
    for shortcut in expected:
        assert GroupMembership.objects.filter(
            person=person, is_auto=True, group__shortcut=shortcut
        ).exists()
    assert GroupMembership.objects.filter(person=candidate.person).count() == len(
        expected
    )


def test_add_candidate_to_candidates_groups__not_a_person(candidate_factory, caplog):
    candidate = candidate_factory(
        candidates_list__election__type=Election.Type.EUROPEAN
    )
    if not caplog.records:
        pytest.fail("Missing expected logging message.")
    for record in caplog.records:
        assert record.levelname == "WARNING"
        msg = "Tried to add candidate without person into candidates group."
        assert record.message == msg
        assert record.candidate_id == candidate.id


@pytest.mark.parametrize(
    "election_type, election_year, team, expected",
    [
        (Election.Type.EUROPEAN, 2024, None, ("pir_candidates_european-2024",)),
        (
            Election.Type.PARLIMENT,
            2021,
            "ks_a",
            ("pir_candidates_parliment-2021", "ksa_candidates_parliment-2021"),
        ),
        (
            Election.Type.PARLIMENT,
            2025,
            "ks_b",
            ("pir_candidates_parliment-2025", "ksb_candidates_parliment-2025"),
        ),
        (
            Election.Type.REGIONAL,
            2020,
            "ks_a",
            ("pir_candidates_regional-2020", "ksa_candidates_regional-2020"),
        ),
        (
            Election.Type.REGIONAL,
            2024,
            "ks_b",
            ("pir_candidates_regional-2024", "ksb_candidates_regional-2024"),
        ),
        (
            Election.Type.SENATE,
            2024,
            "ks_a",
            ("pir_candidates_senate-2024", "ksa_candidates_senate-2024"),
        ),
        (
            Election.Type.SENATE,
            2026,
            "ks_b",
            ("pir_candidates_senate-2026", "ksb_candidates_senate-2026"),
        ),
    ],
)
def test_remove_candidate_from_candidates_groups(
    person, candidate_factory, teams_set, election_type, election_year, team, expected
):
    team = teams_set[team] if team else None
    candidate = candidate_factory(
        person=person,
        candidates_list__election__type=election_type,
        candidates_list__election__year=election_year,
        candidates_list__team=team,
    )
    assert GroupMembership.objects.filter(person=candidate.person).count() == len(
        expected
    )
    candidate.delete()
    assert GroupMembership.objects.filter(person=candidate.person).count() == 0
