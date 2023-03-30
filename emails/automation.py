from .models import EmailAccount


def process_email_account(event):
    """
    Vyhodnotí a provede změny EmailAccount osoby na základě PersonEvent.
    """
    person = event.person

    if event.event == event.Event.MEMBERSHIP_BEGIN:
        if not person.email_accounts.filter(
            is_active=True, email=person.pirate_email
        ).exists():
            EmailAccount.objects.create(
                content_object=person,
                type=EmailAccount.Type.ALIAS,
                email=person.pirate_email,
                alias_targets=[person.registration_email],
                is_active=True,
                is_auto=True,
            )

    elif event.event in [event.Event.MEMBERSHIP_END, event.Event.MEMBERSHIP_EXPULSED]:
        for account in person.email_accounts.filter(is_auto=True, is_active=True):
            account.is_active = False
            account.save()
