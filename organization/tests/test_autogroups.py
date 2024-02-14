import pytest

from people.models import Person

from ..autogroups import (
    get_district_contact_by_koks_group,
    get_party_contact_by_koks_group,
    get_region_contact_by_koks_group,
)
from ..config import (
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


def test_get_party_contact_by_koks_group__new(teams_set):
    group = get_party_contact_by_koks_group()
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "Osoby možné kontaktovat KoKS"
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
    assert group.name == "Osoby možné kontaktovat KoKS"
    assert group.shortcut == "pir_contact-by-koks"
    assert group.team == teams_set["party"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_region_contact_by_koks_group__new(teams_set):
    group = get_region_contact_by_koks_group(teams_set["ks_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "KS KSA osoby možné kontaktovat KoKS"
    assert group.shortcut == "ksa_contact-by-koks"
    assert group.team == teams_set["ks_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_region_contact_by_koks_group__exists(teams_set, group_factory):
    group_factory(
        system_identifier=CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name="KS KSA osoby možné kontaktovat KoKS",
        shortcut="ksa_contact-by-koks",
        team=teams_set["ks_a"],
    )
    group = get_region_contact_by_koks_group(teams_set["ks_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "KS KSA osoby možné kontaktovat KoKS"
    assert group.shortcut == "ksa_contact-by-koks"
    assert group.team == teams_set["ks_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_district_contact_by_koks_group__new(teams_set):
    group = get_district_contact_by_koks_group(teams_set["ms_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "MS KSA-MSA osoby možné kontaktovat KoKS"
    assert group.shortcut == "ksa-msa_contact-by-koks"
    assert group.team == teams_set["ms_a"]
    assert group.system_identifier == CONTACT_BY_KOKS_SYSTEM_IDENTIFIER


def test_get_district_contact_by_koks_group__exists(teams_set, group_factory):
    group_factory(
        system_identifier=CONTACT_BY_KOKS_SYSTEM_IDENTIFIER,
        management=Group.Management.AUTO,
        name="MS KSA-MSA osoby možné kontaktovat KoKS",
        shortcut="ksa-msa_contact-by-koks",
        team=teams_set["ms_a"],
    )
    group = get_district_contact_by_koks_group(teams_set["ms_a"])
    assert group.config is None
    assert group.management == Group.Management.AUTO
    assert group.name == "MS KSA-MSA osoby možné kontaktovat KoKS"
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
