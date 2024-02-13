from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import Q

from people.models import Person, PersonEvent

from ...connections import zulip_api, zulip_db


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


def quote(value):
    return f'"{value}"'


def find_inviters(zulip_db, email, users):
    ids = zulip_db.select_invites(email)
    inviters = (u for u in users if u.id in ids)
    for user in inviters:
        if user.person:
            yield user.person.username
        else:
            yield user.delivery_email


def is_ex_member_or_regp(person):
    if person.status == Person.Status.PERSON:
        if person.personevent_set.filter(
            Q(event=PersonEvent.Event.MEMBERSHIP_BEGIN)
            | Q(event=PersonEvent.Event.SUPPORTER_BEGIN)
        ).exists():
            return True
    return False


class Command(BaseCommand):
    help = "Analyzuje uživatele Zulipu"

    def handle(self, *args, **options):
        users = zulip_db.select_users(with_message_count=True)
        default_stream_names = set(
            zulip_api.get_stream_names(settings.ZULIP_DEFAULT_STREAMS)
        )

        people = Person.objects.all()

        for user in users:
            user.person = None
            user.using_sso = False

            try:
                user.person = next(p for p in people if p.zulip_id == user.id)
                user.using_sso = True
                continue
            except StopIteration:
                pass

            try:
                keycloak_id = user.delivery_email.split("@")[0]
                user.person = next(p for p in people if p.keycloak_id == keycloak_id)
                user.using_sso = True
                continue
            except StopIteration:
                pass

            try:
                delivery_email = user.delivery_email.lower()
                user.person = next(
                    p for p in people if p.registration_email_clean == delivery_email
                )
                continue
            except StopIteration:
                pass

        print(
            "zulip id, octo zulip id, aktivní, sso účet, email, jméno, role, status, ex člen/RegP, username, pozvánky, aktivita, zpráv, streamy"
        )

        for user in users:
            if not user.is_active:
                continue

            if (
                user.using_sso
                and user.person
                and (user.person.is_member_like or user.person.is_supporter_like)
            ):
                # if user.role == zulip_db.GUEST:
                #     print(f"{user.id} , {user.full_name} , {user.delivery_email}")
                continue

            if user.delivery_email.startswith("deleteduser"):
                continue

            stream_names = set(zulip_db.select_stream_names(user.id))

            if user.role == zulip_db.GUEST and stream_names.issubset(
                default_stream_names
            ):
                continue

            if user.person:
                print(
                    ",".join(
                        map(
                            quote,
                            (
                                str(user.id),
                                str(user.person.zulip_id or ""),
                                ane(user.is_active),
                                ane(user.using_sso),
                                user.delivery_email,
                                user.full_name,
                                nice_role(user.role),
                                user.person.get_status_display(),
                                ane(is_ex_member_or_regp(user.person)),
                                user.person.username,
                                " ; ".join(
                                    find_inviters(zulip_db, user.delivery_email, users)
                                ),
                                (
                                    user.last_activity.date()
                                    .isoformat()
                                    .replace("-", "x")
                                    if user.last_activity
                                    else ""
                                ),
                                str(user.message_count),
                                " ; ".join(sorted(stream_names)),
                            ),
                        )
                    )
                )
            else:
                print(
                    ",".join(
                        map(
                            quote,
                            (
                                str(user.id),
                                "",
                                ane(user.is_active),
                                ane(user.using_sso),
                                user.delivery_email,
                                user.full_name,
                                nice_role(user.role),
                                "",
                                "",
                                "",
                                " ; ".join(
                                    find_inviters(zulip_db, user.delivery_email, users)
                                ),
                                (
                                    user.last_activity.date()
                                    .isoformat()
                                    .replace("-", "x")
                                    if user.last_activity
                                    else ""
                                ),
                                str(user.message_count),
                                " ; ".join(sorted(stream_names)),
                            ),
                        )
                    )
                )
