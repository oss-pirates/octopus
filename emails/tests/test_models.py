import pytest
from django.db.utils import IntegrityError
from faker import Faker
from passlib.hash import sha512_crypt

from ..models import EmailAccount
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


def test_email_account__save__maildir__mailbox(email_account_factory, email_domain):
    email_account = email_account_factory(
        type=EmailAccount.Type.MAILBOX, domain=email_domain
    )
    email_account.refresh_from_db()
    assert email_account.maildir == f"{email_domain.name}/{email_account.id}"


def test_email_account__save__maildir__alias(email_account_factory):
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS)
    email_account.refresh_from_db()
    assert email_account.maildir == "/dev/null"


def test_email_account__refresh_group_alias_targets(
    group, group_membership_factory, email_account_factory, mocker
):
    mocker.patch.object(group, "update_email_alias_targets")
    gm1 = group_membership_factory(group=group)
    gm2 = group_membership_factory(group=group)
    email_account = email_account_factory(type=EmailAccount.Type.ALIAS, group=group)
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.registration_email,
    }
    gm3 = group_membership_factory(group=group)
    email_account.refresh_group_alias_targets()
    email_account.refresh_from_db(fields=["alias_targets"])
    assert set(email_account.alias_targets) == {
        gm1.person.registration_email,
        gm2.person.registration_email,
        gm3.person.registration_email,
    }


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
