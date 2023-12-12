import pytest

from ..roundcube import (
    get_group_search_words,
    get_person_search_words,
    make_group_vcard,
    make_person_vcard,
)

pytestmark = pytest.mark.django_db


def test_make_person_vcard(person_factory, teams_set):
    person = person_factory(
        home_team=teams_set["ms_a"],
        username="Bilbo.Baggins",
        display_first_name="Bilbo",
        display_last_name="Baggins",
        pirate_email="bilbo.baggins@pirati.cz",
    )
    vcard = make_person_vcard(person)
    assert (
        vcard
        == """BEGIN:VCARD
VERSION:3.0
N:Baggins;Bilbo;;;
FN:Bilbo Baggins
EMAIL;TYPE=home:bilbo.baggins@pirati.cz
NICKNAME:Bilbo.Baggins
X-DEPARTMENT:KS A – MS A
END:VCARD"""
    )


def test_make_group_vcard(group_factory):
    group = group_factory(name="Společenstvo Prstenu")
    email = "fellowship@onering.biz"
    vcard = make_group_vcard(group, email)
    assert (
        vcard
        == """BEGIN:VCARD
VERSION:3.0
N:Společenstvo Prstenu;;;;
FN:Společenstvo Prstenu
EMAIL;TYPE=home:fellowship@onering.biz
END:VCARD"""
    )


def test_get_person_search_words(person_factory, teams_set):
    person = person_factory(
        home_team=teams_set["ms_a2"],
        username="Smazny.Smak",
        display_first_name="Smažný",
        display_last_name="Šmak",
        pirate_email="smazny.smak@pirati.cz",
    )
    words = get_person_search_words(person)
    assert words == "smazny smak smazny.smak@pirati.cz smazny.smak ks a ms a2"


def test_get_person_search_words__no_home_team(person_factory):
    person = person_factory(
        username="Smazny.Smak",
        display_first_name="Smažný",
        display_last_name="Šmak",
        pirate_email="smazny.smak@pirati.cz",
    )
    words = get_person_search_words(person)
    assert words == "smazny smak smazny.smak@pirati.cz smazny.smak"


def test_get_group_search_words(group_factory):
    group = group_factory(name="Společenstvo Prstenu")
    email = "fellowship@onering.biz"
    words = get_group_search_words(group, email)
    assert words == "spolecenstvo prstenu fellowship@onering.biz"
