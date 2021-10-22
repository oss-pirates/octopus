import warnings

from django.core.management.base import BaseCommand
from sqlalchemy import exc as sa_exc

from people.models import Person

from ...zulipdb import ZulipDB


def nice_role(number):
    if number == 100:
        return "owner"
    if number == 200:
        return "admin"
    if number == 300:
        return "moderator"
    if number == 400:
        return "member"
    if number == 600:
        return "guest"
    raise ValueError(f"Unknown role {number}")


def ane(value):
    if value:
        return "ano"
    return "ne"


def find_inviters(zdb, email, users):
    ids = zdb.select_invites(email)
    inviters = (u for u in users if u.id in ids)
    for user in inviters:
        if user.person:
            yield user.person.username
        else:
            yield user.delivery_email


class Command(BaseCommand):
    help = "Analyzuje uživatele Zulipu"

    def handle(self, *args, **options):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=sa_exc.SAWarning)
            zdb = ZulipDB()
        users = zdb.select_users()

        for user in users:
            user.person = None
            user.using_sso = False

            try:
                user.person = Person.objects.get(zulip_id=user.id)
                user.using_sso = True
                continue
            except Person.DoesNotExist:
                pass

            try:
                keycloak_id = user.delivery_email.split("@")[0]
                user.person = Person.objects.get(keycloak_id=keycloak_id)
                user.using_sso = True
                continue
            except Person.DoesNotExist:
                pass

            try:
                user.person = Person.objects.get(
                    registration_email__iexact=user.delivery_email
                )
                continue
            except Person.DoesNotExist:
                pass

        print(
            "zulip id, aktivní, sso účet, email, jméno, role, status, username, pozvánky, poslední login"
        )

        for user in users:
            if (
                user.using_sso
                and user.person
                and (user.person.is_member_like or user.person.is_supporter_like)
            ):
                # if user.role == ZulipDB.GUEST:
                #     print(f"{user.id} , {user.full_name} , {user.delivery_email}")
                continue

            if user.person:
                print(
                    ",".join(
                        (
                            str(user.id),
                            ane(user.is_active),
                            ane(user.using_sso),
                            user.delivery_email,
                            user.full_name,
                            nice_role(user.role),
                            user.person.get_status_display(),
                            user.person.username,
                            " ; ".join(find_inviters(zdb, user.delivery_email, users)),
                            user.last_login.isoformat(),
                        )
                    )
                )
            else:
                print(
                    ",".join(
                        (
                            str(user.id),
                            ane(user.is_active),
                            ane(user.using_sso),
                            user.delivery_email,
                            user.full_name,
                            nice_role(user.role),
                            "",
                            "",
                            " ; ".join(find_inviters(zdb, user.delivery_email, users)),
                            user.last_login.isoformat(),
                        )
                    )
                )
