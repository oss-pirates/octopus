import pytest
from faker import Faker

from people.models import Person, PersonEvent

from ..models import EmailAccount

pytestmark = pytest.mark.django_db

fake = Faker()


@pytest.fixture(autouse=True)
def automock_process_email_account():
    pass


@pytest.fixture(autouse=True)
def automock_update_person_email_aliases():
    pass


@pytest.fixture(autouse=True)
def automock_update_person_internal_email():
    pass


def test_process_email_account__membership_begin__new_account(
    person_factory, person_event_factory, email_domain_factory
):
    email_domain_factory(name="pirati.cz")
    person = person_factory(status=Person.Status.PERSON, username="John.Wick")
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN)
    account = person.emailaccount_set.exclude(is_internal=True).get()
    assert account.type == EmailAccount.Type.ALIAS
    assert account.email == "john.wick@pirati.cz"
    assert account.alias_targets == [person.registration_email]
    assert account.is_active
    assert account.is_auto
    assert account.has_smtp


@pytest.mark.parametrize(
    "old_type", [EmailAccount.Type.ALIAS, EmailAccount.Type.MAILBOX]
)
@pytest.mark.parametrize("old_is_auto", [True, False])
def test_process_email_account__membership_begin__already_has_active_account(
    person_factory, person_event_factory, email_account_factory, old_type, old_is_auto
):
    person = person_factory(status=Person.Status.PERSON, username="Beatrix.Kiddo")
    account = email_account_factory(
        person=person,
        email="beatrix.kiddo@pirati.cz",
        is_auto=old_is_auto,
        type=old_type,
    )
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN)
    assert person.emailaccount_set.exclude(is_internal=True).count() == 1
    account.refresh_from_db(fields=["is_auto"])
    assert account.is_auto


def test_process_email_account__membership_begin__has_alias_with_old_username(
    person_factory, person_event_factory, email_account_factory
):
    person = person_factory(status=Person.Status.PERSON, username="Dr.Strange")
    account1 = email_account_factory(
        person=person,
        email="stephen.strange@pirati.cz",
        is_auto=False,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[person.registration_email],
    )
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN)
    assert person.emailaccount_set.exclude(is_internal=True).count() == 2
    account1.refresh_from_db(fields=["is_auto"])
    assert not account1.is_auto
    account2 = (
        person.emailaccount_set.exclude(is_internal=True)
        .exclude(id=account1.id)
        .first()
    )
    assert account2.type == EmailAccount.Type.ALIAS
    assert account2.email == "dr.strange@pirati.cz"
    assert account2.alias_targets == [person.registration_email]
    assert account2.is_active
    assert account2.is_auto
    assert account2.has_smtp


@pytest.mark.parametrize("old_is_auto", [True, False])
def test_process_email_account__membership_begin__has_alias_and_active_account(
    person_factory, person_event_factory, email_account_factory, old_is_auto
):
    person = person_factory(status=Person.Status.PERSON, username="Dr.Strange")
    account1 = email_account_factory(
        person=person,
        email="stephen.strange@pirati.cz",
        is_auto=False,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[person.registration_email],
    )
    account2 = email_account_factory(
        person=person,
        email="dr.strange@pirati.cz",
        is_auto=old_is_auto,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[person.registration_email],
    )
    person_event_factory(person=person, event=PersonEvent.Event.MEMBERSHIP_BEGIN)
    assert person.emailaccount_set.exclude(is_internal=True).count() == 2
    account1.refresh_from_db(fields=["is_auto"])
    assert not account1.is_auto
    account2.refresh_from_db(fields=["is_auto"])
    assert account2.is_auto


@pytest.mark.parametrize(
    "end_event",
    [PersonEvent.Event.MEMBERSHIP_END, PersonEvent.Event.MEMBERSHIP_EXPULSED],
)
def test_process_email_account__membership_end__missing_account(
    person_factory, person_event_factory, end_event
):
    person = person_factory(status=Person.Status.MEMBER)
    try:
        person_event_factory(person=person, event=end_event)
    except:
        pytest.fail()


@pytest.mark.parametrize(
    "end_event",
    [PersonEvent.Event.MEMBERSHIP_END, PersonEvent.Event.MEMBERSHIP_EXPULSED],
)
@pytest.mark.parametrize(
    "old_type", [EmailAccount.Type.ALIAS, EmailAccount.Type.MAILBOX]
)
def test_process_email_account__membership_end__account_is_auto(
    person_factory, person_event_factory, email_account_factory, end_event, old_type
):
    person = person_factory(status=Person.Status.MEMBER, username="John.Connor")
    account = email_account_factory(
        person=person,
        email="john.connor@pirati.cz",
        type=old_type,
        alias_targets=[person.registration_email],
        is_auto=True,
    )
    person_event_factory(person=person, event=end_event)
    assert person.emailaccount_set.exclude(is_internal=True).count() == 1
    account.refresh_from_db()
    assert not account.is_active
    assert account.is_auto
    assert account.type == old_type
    assert account.email == "john.connor@pirati.cz"
    if old_type == EmailAccount.Type.ALIAS:
        assert account.alias_targets == [person.registration_email]
    else:
        assert account.alias_targets is None


@pytest.mark.parametrize(
    "end_event",
    [PersonEvent.Event.MEMBERSHIP_END, PersonEvent.Event.MEMBERSHIP_EXPULSED],
)
@pytest.mark.parametrize(
    "old_type", [EmailAccount.Type.ALIAS, EmailAccount.Type.MAILBOX]
)
def test_process_email_account__membership_end__account_is_not_auto(
    person_factory, person_event_factory, email_account_factory, end_event, old_type
):
    person = person_factory(status=Person.Status.MEMBER, username="Bruce.Wayne")
    account = email_account_factory(
        person=person,
        email="bruce.wayne@pirati.cz",
        type=old_type,
        alias_targets=[person.registration_email],
        is_auto=False,
    )
    person_event_factory(person=person, event=end_event)
    assert person.emailaccount_set.exclude(is_internal=True).count() == 1
    account.refresh_from_db()
    assert account.is_active
    assert not account.is_auto
    assert account.type == old_type
    assert account.email == "bruce.wayne@pirati.cz"
    if old_type == EmailAccount.Type.ALIAS:
        assert account.alias_targets == [person.registration_email]
    else:
        assert account.alias_targets is None


@pytest.mark.parametrize("is_auto", [True, False])
def test_update_person_email_aliases__person_alias(
    person_factory, email_account_factory, is_auto
):
    old_registration_email = fake.ascii_email()
    new_registration_email = fake.ascii_email()
    person = person_factory(registration_email=old_registration_email)
    account1 = email_account_factory(
        person=person,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[old_registration_email],
        is_auto=is_auto,
        is_active=True,
    )
    account2 = email_account_factory(
        person=person,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[old_registration_email],
        is_auto=is_auto,
        is_active=False,
    )
    account3 = email_account_factory(
        person=person,
        type=EmailAccount.Type.MAILBOX,
        is_auto=is_auto,
    )
    person.registration_email = new_registration_email
    person.save()
    account1.refresh_from_db()
    account2.refresh_from_db()
    account3.refresh_from_db()
    assert account1.alias_targets == [new_registration_email]
    assert account2.alias_targets == [new_registration_email]
    assert account3.alias_targets is None


def test_update_person_internal_email__create_inactive_person(person_factory):
    person = person_factory(is_active=False)
    assert not person.emailaccount_set.filter(is_internal=True).exists()


def test_update_person_internal_email__create_active_person(person_factory, settings):
    person = person_factory(is_active=True)
    assert person.emailaccount_set.filter(
        is_internal=True,
        is_active=True,
        is_auto=True,
        has_smtp=False,
        email=person.internal_email,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[person.registration_email],
        domain__name=settings.INTERNAL_EMAIL_DOMAIN,
    ).exists()


def test_update_person_internal_email__activate_person(person_factory, settings):
    person = person_factory(is_active=False)
    assert not person.emailaccount_set.filter(is_internal=True).exists()
    person.is_active = True
    person.save()
    assert person.emailaccount_set.filter(
        is_internal=True,
        is_active=True,
        is_auto=True,
        has_smtp=False,
        email=person.internal_email,
        type=EmailAccount.Type.ALIAS,
        alias_targets=[person.registration_email],
        domain__name=settings.INTERNAL_EMAIL_DOMAIN,
    ).exists()


def test_update_person_internal_email__deactivate_person(person_factory):
    person = person_factory(is_active=True)
    assert person.emailaccount_set.filter(is_internal=True).exists()
    person.is_active = False
    person.save()
    assert not person.emailaccount_set.filter(is_internal=True).exists()
