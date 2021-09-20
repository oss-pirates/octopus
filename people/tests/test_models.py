from datetime import date

import pytest
from django.db.utils import IntegrityError
from faker import Faker

from ..models import Person, PersonEvent

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture
def state():
    """Fixtura vracející defaultní state osoby."""
    return {
        "status": Person.PERSON,
        "is_verified": False,
        "is_membership_banned": False,
        "is_supporter_banned": False,
        "valid_supporter_acceptation": False,
        "valid_membership_acceptation": False,
        "valid_membership_application": False,
        "valid_payment": False,
        "is_former_supporter": False,
        "active_suspension_payment": False,
        "active_suspension_other": False,
        "can_be_contacted": True,
    }


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, True),
        (Person.SUPPORTER, False),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_apply_for_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_supporter is expected


def test_person__can_apply_for_supporter__banned(person_factory):
    person = person_factory(status=Person.PERSON, is_supporter_banned=True)
    assert person.can_apply_for_supporter is False


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, True),
        (Person.SUPPORTER, True),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_apply_for_membership(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_apply_for_membership is expected


def test_person__can_apply_for_membership__banned(person_factory):
    person = person_factory(status=Person.PERSON, is_membership_banned=True)
    assert person.can_apply_for_membership is False


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, True),
        (Person.SUPPORTER, False),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__can_change_home_team(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.can_change_home_team is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, False),
        (Person.SUPPORTER, True),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__is_supporter(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_supporter is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, False),
        (Person.SUPPORTER, True),
        (Person.MEMBER, False),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, True),
        (Person.DEAD, False),
    ],
)
def test_person__is_supporter_like(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_supporter_like is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, False),
        (Person.SUPPORTER, False),
        (Person.MEMBER, True),
        (Person.SUSPENDED_MEMBER, False),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__is_member(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_member is expected


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, False),
        (Person.SUPPORTER, False),
        (Person.MEMBER, True),
        (Person.SUSPENDED_MEMBER, True),
        (Person.SUSPENDED_SUPPORTER, False),
        (Person.DEAD, False),
    ],
)
def test_person__is_member_like(person_factory, status, expected):
    person = person_factory(status=status)
    assert person.is_member_like is expected


@pytest.mark.parametrize(
    "display_first_name, display_last_name, expected",
    [
        ("Henry", "Morgan", "Henry Morgan"),
        ("William", None, "William"),
        (None, "Kidd", "Kidd"),
    ],
)
def test_person__display_name(
    person_factory, display_first_name, display_last_name, expected
):
    person = person_factory(
        display_first_name=display_first_name, display_last_name=display_last_name
    )
    assert person.display_name == expected


@pytest.mark.parametrize(
    "official_first_name, official_last_name, expected",
    [
        ("Calico", "Jack", "Calico Jack"),
        ("Francis", None, "Francis"),
        (None, "Drake", "Drake"),
    ],
)
def test_person__display_name__fallback_to_official(
    person_factory, official_first_name, official_last_name, expected
):
    person = person_factory(
        display_first_name=None,
        display_last_name=None,
        official_first_name=official_first_name,
        official_last_name=official_last_name,
    )
    assert person.display_name == expected


def test_person__display_name__no_name(person_factory):
    person = person_factory(
        id=666,
        display_first_name=None,
        display_last_name=None,
        official_first_name=None,
        official_last_name=None,
    )
    assert person.display_name == "bezejmenný 666"


@pytest.mark.parametrize(
    "degree_before_name, official_first_name, official_last_name, degree_after_name, expected",
    [
        ("Ing.", "Howell", "Davis", "Ph.D.", "Ing. Howell Davis Ph.D."),
        (None, "Anny", None, None, "Anny"),
        ("JUDr.", None, "Bonney", None, "JUDr. Bonney"),
    ],
)
def test_person__official_name(
    person_factory,
    degree_before_name,
    official_first_name,
    official_last_name,
    degree_after_name,
    expected,
):
    person = person_factory(
        degree_before_name=degree_before_name,
        official_first_name=official_first_name,
        official_last_name=official_last_name,
        degree_after_name=degree_after_name,
    )
    assert person.official_name == expected


def test_person__official_name__no_name(person_factory):
    person = person_factory(
        id=42,
        degree_before_name=None,
        official_first_name=None,
        official_last_name=None,
        degree_after_name=None,
    )
    assert person.official_name == "bezejmenný 42"


@pytest.mark.parametrize(
    "status, event, expected",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.PERSON, PersonEvent.SUPPORTER_APPLIED, True),
        (Person.PERSON, PersonEvent.MEMBERSHIP_APPLIED, True),
        (Person.PERSON, PersonEvent.PAYMENT_NOTIFICATION, False),
        (Person.MEMBER, PersonEvent.PAYMENT_PAIRED, True),
        (Person.MEMBER, PersonEvent.SUSPENSION_END, False),
        (Person.DEAD, PersonEvent.MEMBERSHIP_APPLIED, False),
    ],
)
def test_person__can_event_happen(person_factory, status, event, expected):
    person = person_factory(status=status)
    assert person.can_event_happen(event) == expected


def test_person__username_clean(person):
    person.username = "Henry.Morgan"
    person.save()
    assert person.username_clean == "henry.morgan"


def test_person__username_clean__remove(person_factory):
    person = person_factory(username="Thomas.Tew")
    person.username = None
    person.save()
    assert person.username_clean is None


def test_person__registration_email_clean(person):
    person.registration_email = "Henry.Morgan@Pirate.sea"
    person.save()
    assert person.registration_email_clean == "henry.morgan@pirate.sea"


def test_person__username__is_unique_case_insensitive(person_factory):
    person_factory(username="William.Kidd")
    with pytest.raises(IntegrityError):
        person_factory(username="william.kidd")


def test_person__registration_email__is_unique_case_insensitive(person_factory):
    person_factory(registration_email="William.Kidd@Pirate.sea")
    with pytest.raises(IntegrityError):
        person_factory(registration_email="william.kidd@pirate.sea")


@pytest.mark.parametrize("email", ["Henry.Morgan@Pirati.CZ", "william.kidd@pirati.cz"])
def test_person__registration_email__banned(person, email):
    person.registration_email = email
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Email @pirati.cz nelze použít jako registrační."


def test_person__home_team__region(person, teams_set):
    person.home_team = teams_set["ks_a"]
    person.save()
    assert person.region == teams_set["ks_a"]
    assert person.district is None


def test_person__home_team__district(person, teams_set):
    person.home_team = teams_set["ms_b"]
    person.save()
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]


def test_person__home_team__wrong_type(person, teams_set):
    person.home_team = teams_set["kf_a"]
    with pytest.raises(ValueError) as excinfo:
        person.save()
    assert str(excinfo.value) == "Wrong type of home_team."


def test_person__home_team__clean(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_b"])
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]
    person.home_team = None
    person.save()
    assert person.region is None
    assert person.district is None


def test_person__home_team__change_district_to_region(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_b"])
    assert person.region == teams_set["ks_b"]
    assert person.district == teams_set["ms_b"]
    person.home_team = teams_set["ks_b"]
    person.save()
    assert person.region == teams_set["ks_b"]
    assert person.district is None


def test_person__home_team_full_name__none(person_factory):
    person = person_factory()
    assert person.home_team_full_name() == ""


def test_person__home_team_full_name__region(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ks_a"])
    assert person.home_team_full_name() == "KS A"


def test_person__home_team_full_name__district(person_factory, teams_set):
    person = person_factory(home_team=teams_set["ms_a"])
    assert person.home_team_full_name() == "KS A – MS A"


@pytest.mark.parametrize(
    "status, expected",
    [
        (Person.PERSON, None),
        (Person.SUPPORTER, None),
        (Person.MEMBER, "blackbeard@pirati.cz"),
        (Person.SUSPENDED_MEMBER, "blackbeard@pirati.cz"),
        (Person.SUSPENDED_SUPPORTER, None),
        (Person.DEAD, None),
    ],
)
def test_person__pirate_email(person_factory, status, expected):
    person = person_factory(status=status, username="Blackbeard")
    assert person.pirate_email == expected


@pytest.mark.parametrize(
    "status, registration_email, contact_email, username, expected",
    [
        (
            Person.PERSON,
            "captain@barbarosa.pi",
            None,
            "Captain.Barbarosa",
            "captain@barbarosa.pi",
        ),
        (
            Person.SUPPORTER,
            "captain.hook@pirate.sea",
            "hook@innocent.sailor",
            "Captain.Hook",
            "hook@innocent.sailor",
        ),
        (
            Person.MEMBER,
            "long.john.silver@pirates.co",
            None,
            "Long.John.Silver",
            "long.john.silver@pirati.cz",
        ),
        (
            Person.MEMBER,
            "jack.sparrow@swimming.fun",
            "jack@sparrow.name",
            "Jack.Sparrow",
            "jack@sparrow.name",
        ),
    ],
)
def test_person__first_available_email(
    person_factory, status, registration_email, contact_email, username, expected
):
    person = person_factory(
        status=status,
        registration_email=registration_email,
        contact_email=contact_email,
        username=username,
    )
    assert person.first_available_email == expected


def test_person__contact_addresses_is_same(person_factory):
    person = person_factory(
        permanent_address_name=fake.company(),
        permanent_address_street=fake.street_address(),
        permanent_address_city=fake.city(),
        permanent_address_zip=fake.postcode(),
        contact_address_name=fake.company(),
        contact_address_street=fake.street_address(),
        contact_address_city=fake.city(),
        contact_address_zip=fake.postcode(),
        contact_address_is_same=True,
    )
    person.refresh_from_db()
    assert person.contact_address_name == person.permanent_address_name
    assert person.contact_address_street == person.permanent_address_street
    assert person.contact_address_city == person.permanent_address_city
    assert person.contact_address_zip == person.permanent_address_zip
    assert person.contact_address_is_same is True


def test_person__contact_addresses_is_not_same(person_factory):
    name = fake.company()
    street = fake.street_address()
    city = fake.city()
    zip = fake.postcode()
    person = person_factory(
        permanent_address_name=fake.company(),
        permanent_address_street=fake.street_address(),
        permanent_address_city=fake.city(),
        permanent_address_zip=fake.postcode(),
        contact_address_name=name,
        contact_address_street=street,
        contact_address_city=city,
        contact_address_zip=zip,
        contact_address_is_same=False,
    )
    person.refresh_from_db()
    assert person.contact_address_name == name
    assert person.contact_address_street == street
    assert person.contact_address_city == city
    assert person.contact_address_zip == zip
    assert person.contact_address_is_same is False


def test_person__contact_addresses_is_same__by_values(person_factory):
    name = fake.company()
    street = fake.street_address()
    city = fake.city()
    zip = fake.postcode()
    person = person_factory(
        permanent_address_name=name,
        permanent_address_street=street,
        permanent_address_city=city,
        permanent_address_zip=zip,
        contact_address_name=name,
        contact_address_street=street,
        contact_address_city=city,
        contact_address_zip=zip,
        contact_address_is_same=False,
    )
    person.refresh_from_db()
    assert person.contact_address_name == person.permanent_address_name
    assert person.contact_address_street == person.permanent_address_street
    assert person.contact_address_city == person.permanent_address_city
    assert person.contact_address_zip == person.permanent_address_zip
    assert person.contact_address_is_same is True


@pytest.mark.parametrize(
    "status, event",
    [
        # NOTE: jen pár namátkových příkladů, je tam moc kombinací
        (Person.MEMBER, PersonEvent.SUPPORTER_APPLIED),
        (Person.PERSON, PersonEvent.PAYMENT_REMINDER),
        (Person.MEMBER, PersonEvent.SUSPENSION_END),
        (Person.DEAD, PersonEvent.MEMBERSHIP_APPLIED),
    ],
)
def test_person_event__unexpected_event(
    person_factory, person_event_factory, status, event
):
    person = person_factory(status=status)
    with pytest.raises(ValueError) as excinfo:
        person_event_factory(person=person, event=event)

    msg = "Nepovolená událost '{}' pro osobu ID '{}' se statusem '{}'".format(
        next(val for key, val in PersonEvent.EVENT_CHOICES if key == event),
        person.id,
        next(val for key, val in Person.STATUS_CHOICES if key == status),
    )
    assert str(excinfo.value) == msg


def test_person_event__unexpected_event__allow_update(person, person_event_factory):
    event = person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    person.state = Person.MEMBER
    person.save()
    event.note = "just a test"
    try:
        event.save()
    except ValueError:
        pytest.fail("Unexpected ValueError on PersonEvent update.")


def test_person_event__get_events_list(person_factory, person_event_factory):
    person = person_factory()
    another = person_factory()

    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person_event_factory(
        person=another, date=date(2020, 1, 2), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    person_event_factory(
        person=person, date=date(2020, 1, 3), event=PersonEvent.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_person_event__get_events_list__ordering(person, person_event_factory):
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.REGISTRATION
    )
    person_event_factory(
        person=person, date=date(2020, 1, 2), event=PersonEvent.MEMBERSHIP_APPLIED
    )
    person_event_factory(
        person=person, date=date(2020, 1, 1), event=PersonEvent.SUPPORTER_APPLIED
    )

    expected = [
        PersonEvent.REGISTRATION,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.MEMBERSHIP_APPLIED,
    ]
    assert PersonEvent.get_events_list(person) == expected


def test_person_event__determine_state__events_without_effect(state):
    events = [
        PersonEvent.PAYMENT_REMINDER,
        PersonEvent.PAYMENT_NOTIFICATION,
        PersonEvent.MEMBERSHIP_APPLIED,
        PersonEvent.SUPPORTER_APPLIED,
        PersonEvent.VERIFICATION_APPLIED,
        PersonEvent.REGISTRATION,
    ]
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.VERIFICATION_DONE,
            ],
            {"is_verified": True},
        ),
        (
            [
                PersonEvent.VERIFICATION_DONE,
                PersonEvent.VERIFICATION_CANCELLED,
            ],
            {"is_verified": False},
        ),
        (
            [
                PersonEvent.VERIFICATION_DONE,
                PersonEvent.VERIFICATION_CANCELLED,
                PersonEvent.VERIFICATION_DONE,
            ],
            {"is_verified": True},
        ),
    ],
)
def test_person_event__determine_state__verification(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.PERSON},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
                PersonEvent.MEMBERSHIP_BEGIN,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.PERSON},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"status": Person.PERSON},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.PERSON},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"status": Person.PERSON, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"is_membership_banned": True},
        ),
    ],
)
def test_person_event__determine_state__membership(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
            ],
            {"status": Person.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
            ],
            {"status": Person.PERSON, "is_former_supporter": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_END,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {"status": Person.SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BAN,
            ],
            {"is_supporter_banned": True},
        ),
    ],
)
def test_person_event__determine_state__supporter(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
            ],
            {"status": Person.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
            ],
            {"status": Person.SUSPENDED_MEMBER, "active_suspension_payment": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_END,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_END,
            ],
            {"status": Person.SUSPENDED_MEMBER, "active_suspension_payment": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.SUSPENDED_MEMBER, "active_suspension_other": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_END,
                PersonEvent.SUSPENSION_PAYMENT_END,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT_END,
                PersonEvent.SUSPENSION_END,
            ],
            {"status": Person.MEMBER},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_BEGIN,
                PersonEvent.SUSPENSION_BEGIN,
                PersonEvent.SUSPENSION_PAYMENT,
            ],
            {
                "status": Person.SUSPENDED_MEMBER,
                "active_suspension_other": True,
                "active_suspension_payment": True,
            },
        ),
    ],
)
def test_person_event__determine_state__membership_suspension(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
            ],
            {"status": Person.SUSPENDED_SUPPORTER, "is_former_supporter": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
                PersonEvent.SUPPORTER_SUSPENSION_END,
            ],
            {"status": Person.SUPPORTER, "is_former_supporter": True},
        ),
    ],
)
def test_person_event__determine_state__supporter_suspension(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        ([PersonEvent.DEATH], {"status": Person.DEAD, "can_be_contacted": False}),
    ],
)
def test_person_event__determine_state__death(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BEGIN,
            ],
            {
                "valid_supporter_acceptation": True,
                "is_former_supporter": True,
                "status": Person.SUPPORTER,
            },
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_END_UNVERIFIED,
            ],
            {"valid_supporter_acceptation": True},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_END,
            ],
            {"valid_supporter_acceptation": False},
        ),
        (
            [
                PersonEvent.SUPPORTER_ACCEPTED,
                PersonEvent.SUPPORTER_BAN,
            ],
            {"valid_supporter_acceptation": False, "is_supporter_banned": True},
        ),
    ],
)
def test_person_event__determine_state__valid_supporter_acceptation(
    events, effect, state
):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
            ],
            {"valid_membership_acceptation": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_acceptation": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_ACCEPTED,
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"valid_membership_acceptation": False, "is_membership_banned": True},
        ),
    ],
)
def test_person_event__determine_state__valid_membership_acceptation(
    events, effect, state
):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
            ],
            {"valid_membership_application": True},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_END,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_EXPULSED,
            ],
            {"valid_membership_application": False},
        ),
        (
            [
                PersonEvent.MEMBERSHIP_APPLICATION,
                PersonEvent.MEMBERSHIP_BAN,
            ],
            {"valid_membership_application": False, "is_membership_banned": True},
        ),
    ],
)
def test_person_event__determine_state__valid_membership_application(
    events, effect, state
):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


@pytest.mark.parametrize(
    "events, effect",
    [
        ([PersonEvent.PAYMENT_PAIRED], {"valid_payment": True}),
        (
            [PersonEvent.PAYMENT_PAIRED, PersonEvent.MEMBERSHIP_END],
            {"valid_payment": False},
        ),
        (
            [PersonEvent.PAYMENT_PAIRED, PersonEvent.MEMBERSHIP_EXPULSED],
            {"valid_payment": False},
        ),
    ],
)
def test_person_event__determine_state__valid_payment(events, effect, state):
    state.update(effect)
    assert PersonEvent.determine_state(events) == state


def test_person_event__person_changes__verification(
    person_factory, person_event_factory
):
    person = person_factory(is_verified=False)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_DONE)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is True


def test_person_event__person_changes__verification_cancelled(
    person_factory, person_event_factory
):
    person = person_factory(is_verified=True)
    person_event_factory(person=person, event=PersonEvent.VERIFICATION_CANCELLED)
    person.refresh_from_db(fields=["is_verified"])
    assert person.is_verified is False


def test_person_event__person_changes__supporter_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.PERSON)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER


def test_person_event__person_changes__supporter_end_unverified(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END_UNVERIFIED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.PERSON


def test_person_event__person_changes__supporter_end(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.PERSON


def test_person_event__person_changes__supporter_ban(
    person_factory, person_event_factory
):
    person = person_factory(is_supporter_banned=False)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_BAN)
    person.refresh_from_db(fields=["is_supporter_banned"])
    assert person.is_supporter_banned is True


def test_person_event__person_changes__supporter_suspension_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_SUSPENSION_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_SUPPORTER


def test_person_event__person_changes__supporter_suspension_end(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUSPENDED_SUPPORTER)
    person_event_factory(person=person, event=PersonEvent.SUPPORTER_SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUPPORTER


def test_person_event__person_changes__membership_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.PERSON)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.MEMBER


def test_person_event__person_changes__membership_end__former_citizen(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.MEMBER)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.PERSON


def test_person_event__person_changes__membership_end__former_supporter(
    person_factory, person_event_factory, date_gen
):
    person = person_factory(status=Person.PERSON)
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.SUPPORTER_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_BEGIN
    )
    person_event_factory(
        person=person, date=next(date_gen), event=PersonEvent.MEMBERSHIP_END
    )
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.PERSON


def test_person_event__person_changes__membership_ban(
    person_factory, person_event_factory
):
    person = person_factory(is_membership_banned=False)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_BAN)
    person.refresh_from_db(fields=["is_membership_banned"])
    assert person.is_membership_banned is True


def test_person_event__person_changes__suspension_begin(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_BEGIN)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_MEMBER


def test_person_event__person_changes__suspension_payment(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_MEMBER


def test_person_event__person_changes__suspension_end(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.MEMBER


def test_person_event__person_changes__suspension_end__with_payment_suspension(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_MEMBER


def test_person_event__person_changes__suspension_payment_end(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.MEMBER


def test_person_event__person_changes__suspension_payment_end__with_other_suspesnion(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.SUSPENDED_MEMBER)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_BEGIN)
    person_event_factory(person=person, event=PersonEvent.SUSPENSION_PAYMENT_END)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.SUSPENDED_MEMBER


def test_person_event__person_changes__membership_expulsed(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.MEMBER)
    person_event_factory(person=person, event=PersonEvent.MEMBERSHIP_EXPULSED)
    person.refresh_from_db(fields=["status"])
    assert person.status == Person.PERSON


def test_person_event__person_changes__death(person_factory, person_event_factory):
    person = person_factory(status=Person.PERSON)
    person_event_factory(person=person, event=PersonEvent.DEATH)
    person.refresh_from_db(fields=["status", "can_be_contacted"])
    assert person.status == Person.DEAD
    assert person.can_be_contacted is False


def test_person_event__person_changes__can_be_contacted__persists_false(
    person_factory, person_event_factory
):
    person = person_factory(status=Person.PERSON, can_be_contacted=False)
    assert person.can_be_contacted is False
    # test with any but DEATH event
    person_event_factory(person=person, event=PersonEvent.REGISTRATION)
    person.refresh_from_db(fields=["can_be_contacted"])
    assert person.can_be_contacted is False


def test_person_event__person_changes__membership_begin__set_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.PERSON,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_BEGIN, date=date(2000, 1, 5)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment == date(2000, 1, 1)
    assert person.next_payment == date(2001, 1, 5)


def test_person_event__person_changes__membership_end__reset_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.MEMBER,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_END, date=date(2000, 5, 6)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment is None
    assert person.next_payment is None


def test_person_event__person_changes__membership_expulsed__reset_payment_date(
    person_factory, person_event_factory
):
    person = person_factory(
        status=Person.MEMBER,
        last_payment=date(2000, 1, 1),
        next_payment=date(2001, 1, 1),
    )
    person_event_factory(
        person=person, event=PersonEvent.MEMBERSHIP_EXPULSED, date=date(2000, 7, 7)
    )
    person.refresh_from_db(fields=["last_payment", "next_payment"])
    assert person.last_payment is None
    assert person.next_payment is None
