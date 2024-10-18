from django.conf import settings
from unidecode import unidecode

from organization.config import TERMINATED_GROUP_NAME_PREFIX
from organization.models import Group

from .models import EmailAccount, EmailDomain
from .utils import make_pirate_email


def process_email_account(event):
    """
    Vyhodnotí a provede změny EmailAccount osoby na základě PersonEvent.
    """
    person = event.person

    if event.event == event.Event.MEMBERSHIP_BEGIN:
        email = make_pirate_email(person)
        account = person.emailaccount_set.filter(
            is_active=True, is_auto=False, email=email
        ).first()
        if account:
            account.is_auto = True
            account.save()
        elif not person.emailaccount_set.filter(is_active=True, email=email).exists():
            EmailAccount.objects.create(
                email=email,
                type=EmailAccount.Type.ALIAS,
                person=person,
                alias_targets=[person.registration_email],
                is_active=True,
                is_auto=True,
                has_smtp=True,
            )

    elif event.event in [event.Event.MEMBERSHIP_END, event.Event.MEMBERSHIP_EXPULSED]:
        for account in person.emailaccount_set.filter(is_auto=True, is_active=True):
            account.is_active = False
            account.save()


def update_person_email_aliases(person):
    """
    Aktualizuje cíle pro alias pro osobu.
    """
    for account in person.emailaccount_set.filter(type=EmailAccount.Type.ALIAS):
        account.alias_targets = [person.registration_email]
        account._change_reason = "změna registračního emailu uživatele"
        account.save()


def update_person_internal_email(person):
    """
    Vytváří či maže interní UUID emaily.
    """
    account = person.emailaccount_set.filter(is_internal=True).first()
    if person.is_active and not account:
        domain, _ = EmailDomain.objects.get_or_create(
            name=settings.INTERNAL_EMAIL_DOMAIN
        )
        EmailAccount.objects.create(
            email=person.internal_email,
            domain=domain,
            type=EmailAccount.Type.ALIAS,
            person=person,
            alias_targets=[person.registration_email],
            is_internal=True,
            is_active=True,
            is_auto=True,
            has_smtp=False,
        )
    elif not person.is_active and account:
        account.delete()


def create_email_accounts_for_pms():
    groups = Group.objects.filter(shortcut__endswith="_pms_clenove")
    for group in groups:
        name = group.name
        if name.startswith(TERMINATED_GROUP_NAME_PREFIX):
            name = name[len(TERMINATED_GROUP_NAME_PREFIX) + 5 :]
        else:
            name = name[4:]
        name = unidecode(name).lower().replace(" ", "").replace("-", "")
        main_email = f"predsednictvo-{name}@{settings.EMAIL_DOMAIN}"
        if EmailAccount.objects.filter(email=main_email).exists():
            continue

        main_account = EmailAccount.objects.create(
            type=EmailAccount.Type.ALIAS,
            email=main_email,
            group=group,
            has_smtp=False,
            is_auto=True,
        )
        EmailAccount.objects.create(
            type=EmailAccount.Type.ALIAS,
            email=f"predsednictvo-ms{name}@pirati.cz",
            account=main_account,
            has_smtp=False,
            is_auto=True,
        )
        ms_account = EmailAccount.objects.create(
            type=EmailAccount.Type.ALIAS,
            email=f"{name}@pirati.cz",
            account=main_account,
            has_smtp=False,
            is_auto=True,
        )
        EmailAccount.objects.create(
            type=EmailAccount.Type.ALIAS,
            email=f"ms{name}@pirati.cz",
            account=ms_account,
            has_smtp=False,
            is_auto=True,
        )
