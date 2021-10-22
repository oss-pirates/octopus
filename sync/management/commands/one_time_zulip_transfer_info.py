import warnings

from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from sqlalchemy import exc as sa_exc

from ...zulipapi import ZulipAPI
from ...zulipdb import ZulipDB

TRANSFER_SUBJECT = "Převeďte si prosím Zulip účet na Pirátskou identitu"
TRANSFER_EMAIL = """Dobrý den,

Váš Pirátský Zulip účet na zulip.pirati.cz není propojen s Pirátskou identitou. Pro zachování funkčnosti je třeba účty propojit.

Stačí, když si v uživatelském nastavení na https://zulip.pirati.cz nastavíte stejný registrační e-mail, který máte nastaven v Pirátské identitě na https://auth.pirati.cz

Během několika minut dojde k propojení účtů. K přihlášení do Zulipu bude poté sloužit Pirátská identita (místo e-mailu a hesla).

Pokud účet v Pirátské identitě zatím nemáte, zaregistrujte si ho na https://auth.pirati.cz

S pozdravem, Technický odbor, Piráti
"""
TRANSFER_MESSAGE = """Váš účet není propojen s Pirátskou identitou. Pro zachování funkčnosti je třeba účty propojit.

Stačí, když si v uživatelském nastavení Zulipu nastavíte stejný registrační e-mail, který máte nastaven v Pirátské identitě na https://auth.pirati.cz

Během několika minut dojde k propojení účtů. K přihlášení do Zulipu bude poté sloužit Pirátská identita (místo e-mailu a hesla).

Pokud účet v Pirátské identitě zatím nemáte, zaregistrujte si ho na https://auth.pirati.cz"""


class Command(BaseCommand):
    help = "Odešle nespárovaným uživatelům Zulipu upozornění, že si mají převést účet na SSO"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry", action="store_true", help="Dry run without modyfying data."
        )

    def handle(self, *args, **options):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=sa_exc.SAWarning)
            zdb = ZulipDB()
        zapi = ZulipAPI()
        users = zdb.select_users()

        users = [u for u in users if not u.delivery_email.endswith("@zulip.pirati.cz")]
        users.sort(key=lambda u: u.id)
        for user in users:
            if not options["dry"]:
                zapi.send_message_to_user(user.id, TRANSFER_MESSAGE)
                send_mail(TRANSFER_SUBJECT, TRANSFER_EMAIL, None, [user.delivery_email])
            self.stdout.write(f" + notified {user.id:4d} | {user.delivery_email}")
