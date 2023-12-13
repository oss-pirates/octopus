import pytest

from organization.models import Team, TeamMembership

from ..config import PIRATES_PARTY_SHORTCUT
from ..models import Election

pytestmark = pytest.mark.django_db


@pytest.fixture
def chairmans_set(teams_set, team_factory, team_membership_factory):
    rp = team_factory(type=Team.Type.RP, parent=teams_set["cen"])
    team_membership_factory(
        team=rp,
        role=TeamMembership.Role.HEAD,
        person__official_first_name="SpongeBob",
        person__official_last_name="SquarePants",
        person__degree_before_name="",
        person__degree_after_name="",
    )
    team_membership_factory(
        team=teams_set["pks_a"],
        role=TeamMembership.Role.HEAD,
        person__official_first_name="Sandy",
        person__official_last_name="Cheeks",
        person__degree_before_name="",
        person__degree_after_name="",
    )
    team_membership_factory(
        team=teams_set["pks_b"],
        role=TeamMembership.Role.HEAD,
        person__official_first_name="Patrick",
        person__official_last_name="Star",
        person__degree_before_name="",
        person__degree_after_name="",
    )


@pytest.mark.parametrize(
    "election_type, name, job",
    [
        (Election.Type.SENATE, "SpongeBob SquarePants", "předseda strany"),
        (Election.Type.PARLIMENT, "SpongeBob SquarePants", "předseda strany"),
        (Election.Type.EUROPEAN, "SpongeBob SquarePants", "předseda strany"),
        (Election.Type.REGIONAL, "SpongeBob SquarePants", "předseda strany"),
        (Election.Type.PRESIDENT, "SpongeBob SquarePants", "předseda strany"),
        (Election.Type.MUNICIPAL, "Sandy Cheeks", "předseda krajského sdružení - KS A"),
    ],
)
def test_save__set_eligible_person(
    chairmans_set,
    teams_set,
    election_factory,
    candidates_list_factory,
    candidates_list_party_factory,
    election_type,
    name,
    job,
):
    election = election_factory(type=election_type)
    candidates_list = candidates_list_factory(election=election, team=teams_set["ks_a"])
    clp1 = candidates_list_party_factory(
        candidates_list=candidates_list, election_party__shortcut=PIRATES_PARTY_SHORTCUT
    )
    assert clp1.eligible_person_name == name
    assert clp1.eligible_person_job == job
    clp2 = candidates_list_party_factory(
        candidates_list=candidates_list, election_party__shortcut="CCCP"
    )
    assert clp2.eligible_person_name == ""
    assert clp2.eligible_person_job == ""


def test_save__set_eligible_person__municipal_by_ms(
    chairmans_set,
    teams_set,
    election_factory,
    candidates_list_factory,
    candidates_list_party_factory,
):
    election = election_factory(type=Election.Type.MUNICIPAL)
    candidates_list = candidates_list_factory(election=election, team=teams_set["ms_a"])
    clp1 = candidates_list_party_factory(
        candidates_list=candidates_list, election_party__shortcut=PIRATES_PARTY_SHORTCUT
    )
    assert clp1.eligible_person_name == "Sandy Cheeks"
    assert clp1.eligible_person_job == "předseda krajského sdružení - KS A"
    clp2 = candidates_list_party_factory(
        candidates_list=candidates_list, election_party__shortcut="CCCP"
    )
    assert clp2.eligible_person_name == ""
    assert clp2.eligible_person_job == ""


def test_save__set_eligible_person__dont_override(
    chairmans_set, teams_set, candidates_list_party_factory
):
    clp = candidates_list_party_factory(
        candidates_list__team=teams_set["ks_a"],
        election_party__shortcut=PIRATES_PARTY_SHORTCUT,
        eligible_person_name="Squidward Tentacles",
        eligible_person_job="cook",
    )
    clp.save()
    assert clp.eligible_person_name == "Squidward Tentacles"
    assert clp.eligible_person_job == "cook"
