from .models import EmailAccount
from .utils import make_pirate_email


def process_email_account(event):
    """
    Vyhodnotí a provede změny EmailAccount osoby na základě PersonEvent.
    """
    person = event.person

    if event.event == event.Event.MEMBERSHIP_BEGIN:
        email = make_pirate_email(person)
        if not person.emailaccount_set.filter(is_active=True, email=email).exists():
            EmailAccount.objects.create(
                email=email,
                type=EmailAccount.Type.ALIAS,
                person=person,
                alias_targets=[person.registration_email],
                is_active=True,
                is_auto=True,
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
