import pytest
from django.db.utils import IntegrityError
from faker import Faker
from passlib.hash import sha512_crypt

from ..models import NO_REPLY_TARGETS, EmailAccount
from ..utils import SMTP_PASS_BYTES

pytestmark = pytest.mark.django_db

fake = Faker()


def test_email_domain__save__lower_name(email_domain_factory):
    email_domain = email_domain_factory(name="Pirati.CZ")
    assert email_domain.name == "pirati.cz"


def test_email_account__save__mailbox__password_not_empty(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.MAILBOX, password=None)
    assert len(email_account.password) > SMTP_PASS_BYTES


def test_email_account__save__mailbox__has_smtp(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX, has_smtp=False
    )
    assert email_account.has_smtp


def test_email_account__save__has_smtp__password_not_empty(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.ALIAS, has_smtp=True, password=None
    )
    assert len(email_account.password) > SMTP_PASS_BYTES


def test_email_account__save__sender__password_not_empty(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.SENDER, password=None)
    assert len(email_account.password) > SMTP_PASS_BYTES


def test_email_account__save__sender__has_smtp(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.SENDER, has_smtp=False)
    assert email_account.has_smtp


def test_email_account__unique_active_email(email_account_factory):
    email = "please@mail.me"
    email_account_factory(email=email, is_active=False)
    email_account_factory(email=email, is_active=False)
    email_account_factory(email=email, is_active=True)
    with pytest.raises(IntegrityError):
        email_account_factory(email=email, is_active=True)


def test_email_account__reset_password(email_account):
    password = email_account.reset_password()
    email_account.refresh_from_db(fields=["password"])
    assert len(password) >= SMTP_PASS_BYTES
    assert sha512_crypt.verify(password, email_account.password)


def test_email_account__save__lower_email(email_account_factory):
    email_account = email_account_factory(email="BigLetters@Pirati.CZ")
    assert email_account.email == "bigletters@pirati.cz"


def test_email_account__save__person_alias(person, email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, person=person)
    assert email_account.alias_targets == [person.registration_email]


def test_email_account__save__person_mailbox(person, email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX,
        person=person,
        alias_targets=[fake.ascii_email()],
    )
    assert email_account.alias_targets is None


def test_email_account__save__group_alias(
    group, group_membership_factory, email_account_factory
):
    gm1 = group_membership_factory(group=group)
    gm2 = group_membership_factory(group=group)
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.registration_email,
    }


def test_email_account__save__group_alias__clean_targets_for_inactive_account(
    group, group_membership_factory, email_account_factory
):
    gm1 = group_membership_factory(group=group)
    gm2 = group_membership_factory(group=group)
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.registration_email,
    }
    email_account.is_active = False
    email_account.save()
    assert not email_account.alias_targets


def test_email_account__save__group_mailbox(
    group, group_membership_factory, email_account_factory
):
    group_membership_factory(group=group)
    group_membership_factory(group=group)
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX,
        group=group,
        alias_targets=[fake.ascii_email(), fake.ascii_email()],
    )
    assert email_account.alias_targets is None


@pytest.mark.parametrize(
    "target_type", [EmailAccount.Type.ALIAS, EmailAccount.Type.MAILBOX]
)
def test_email_account__save__account_alias(target_type, person, email_account_factory):
    target_account = email_account_factory(type=target_type, person=person)
    email_account = email_account_factory(
        type=EmailAccount.Type.ALIAS, account=target_account
    )
    assert email_account.alias_targets == [target_account.email]


def test_email_account__save__account_mailbox(person, email_account_factory):
    target_account = email_account_factory(person=person)
    with pytest.raises(ValueError):
        email_account_factory(type=EmailAccount.Type.MAILBOX, account=target_account)


def test_email_account__save__sender__account(person, email_account_factory):
    target_account = email_account_factory(person=person)
    with pytest.raises(ValueError):
        email_account_factory(type=EmailAccount.Type.SENDER, account=target_account)


def test_email_account__save__sender__person(person, email_account_factory):
    with pytest.raises(ValueError):
        email_account_factory(type=EmailAccount.Type.SENDER, person=person)


def test_email_account__save__sender__group(group, email_account_factory):
    with pytest.raises(ValueError):
        email_account_factory(type=EmailAccount.Type.SENDER, group=group)


def test_email_account__save__maildir__mailbox(email_account_factory, email_domain):
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX, domain=email_domain
    )
    email_account.refresh_from_db()
    assert email_account.maildir == f"{email_domain.name}/{email_account.id}"


def test_email_account__save__maildir__alias(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS)
    email_account.refresh_from_db()
    assert email_account.maildir is None


def test_email_account__save__wrong_target(
    email_account_factory, person, group, email_account
):
    with pytest.raises(ValueError):
        email_account_factory(person=person, group=group)
    with pytest.raises(ValueError):
        email_account_factory(person=person, account=email_account)
    with pytest.raises(ValueError):
        email_account_factory(person=person, is_system=True)
    with pytest.raises(ValueError):
        email_account_factory(group=group, account=email_account)
    with pytest.raises(ValueError):
        email_account_factory(group=group, is_system=True)
    with pytest.raises(ValueError):
        email_account_factory(account=email_account, is_system=True)


def test_email_account__save__allowed_send_as__null_when_empty(email_account_factory):
    email_account = email_account_factory(allowed_send_as=[])
    assert email_account.allowed_send_as is None


def test_email_account__refresh_group_alias_targets(
    group, group_membership_factory, email_account_factory, mocker
):
    mocker.patch.object(group, "update_email_alias_targets")
    gm1 = group_membership_factory(group=group)
    gm2 = group_membership_factory(group=group)
    email_account_factory(
        email="elvis@pirati.cz", type=EmailAccount.Type.ALIAS, person=gm2.person
    )
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.pirate_email,
    }
    gm3 = group_membership_factory(group=group)
    email_account_factory(
        email="marylin@pirati.cz", type=EmailAccount.Type.MAILBOX, person=gm3.person
    )
    email_account.refresh_group_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.pirate_email,
        gm3.person.pirate_email,
    }


def test_email_account__refresh_group_alias_targets__empty(
    group, group_membership_factory, email_account_factory, mocker, settings
):
    mocker.patch.object(group, "update_email_alias_targets")
    gm1 = group_membership_factory(group=group)
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert email_account.alias_targets == [gm1.person.registration_email]
    gm1.delete()
    email_account.refresh_group_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert email_account.alias_targets == [settings.EMPTY_ALIAS_EMAIL]


def test_email_account__refresh_group_alias_targets__not_for_mailbox(
    group, group_membership_factory, email_account_factory, mocker
):
    mocker.patch.object(group, "update_email_alias_targets")
    group_membership_factory(group=group)
    group_membership_factory(group=group)
    email_account = email_account_factory(type=EmailAccount.Type.MAILBOX, group=group)
    assert not email_account.alias_targets
    group_membership_factory(group=group)
    email_account.refresh_group_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert not email_account.alias_targets


def test_email_account__save__domain(email_account_factory, email_domain_factory):
    domain = email_domain_factory(name="pirati.cz")
    email_account = email_account_factory(email="info@pirati.cz", domain=None)
    email_account.refresh_from_db()
    assert email_account.domain == domain


def test_email_account__save__update_related_account(person, email_account_factory):
    parent_account = email_account_factory(person=person)
    child_account = email_account_factory(
        type=EmailAccount.Type.ALIAS, account=parent_account
    )
    new_email = fake.ascii_email()
    parent_account.email = new_email
    parent_account.save()
    child_account.refresh_from_db()
    assert child_account.alias_targets == [new_email]


def test_email_account__save__sender__no_reply_targets(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.SENDER, is_system=True)
    assert email_account.alias_targets == NO_REPLY_TARGETS


def test_email_account__save__alias__clear_no_reply_targets(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.SENDER, is_system=True, alias_targets=NO_REPLY_TARGETS
    )
    email_account.type = EmailAccount.Type.ALIAS
    email_account.save()
    assert email_account.alias_targets is None


def test_email_account__save__mailbox__clear_no_reply_targets(email_account_factory):
    email_account = email_account_factory(
        type=EmailAccount.Type.SENDER, is_system=True, alias_targets=NO_REPLY_TARGETS
    )
    email_account.type = EmailAccount.Type.MAILBOX
    email_account.save()
    assert email_account.alias_targets is None


def test_email_account__save__group_alias__empty_targets(
    email_account_factory, group, settings
):
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert email_account.alias_targets == [settings.EMPTY_ALIAS_EMAIL]


def test_email_account__save__update_pirate_email(email_account_factory, person):
    email_account = email_account_factory(
        email="marx@pirati.cz", type=EmailAccount.Type.ALIAS, person=person
    )
    person.refresh_from_db(fields=["pirate_email"])
    assert person.pirate_email == "marx@pirati.cz"


def test_email_account__save__update_pirate_email__deactivate(
    email_account_factory, person
):
    email_account = email_account_factory(
        email="marx@pirati.cz", type=EmailAccount.Type.ALIAS, person=person
    )
    person.refresh_from_db(fields=["pirate_email"])
    assert person.pirate_email == "marx@pirati.cz"
    email_account.is_active = False
    email_account.save()
    person.refresh_from_db(fields=["pirate_email"])
    assert person.pirate_email is None
