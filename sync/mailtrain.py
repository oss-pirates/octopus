from organization.models import Team
from people.models import Person

from .models import MailtrainTeamShare


def get_person_namespaces(person):
    """
    Vrací množinu Mailtrain namespaces ID dle členství v týmech.
    """
    return set(
        person.teammembership_set.active()
        .exclude(team__mailtrainteamshare=None)
        .values_list("team__mailtrainteamshare__namespace_id", flat=True)
    )


def get_managed_namespaces():
    """
    Vrací množinu Mailtrain namespaces ID spravovaných v Chobotnici.
    """
    return set(MailtrainTeamShare.objects.values_list("namespace_id", flat=True))


def sync_user_ids_from_mailtrain(mailtrain_db, *, dry_run=False, printer=print):
    users = mailtrain_db.select_users()
    data = {u.username: u.id for u in users}

    for person in Person.objects.filter(
        username_clean__in=data.keys(), mailtrain_id=None
    ):
        mailtrain_id = data[person.username_clean]
        person.mailtrain_id = mailtrain_id
        printer(f"   + {mailtrain_id} for {person}")
        if not dry_run:
            person.save_without_historical_record()


def sync_subs_from_nalodeni_to_mailtrain(
    nalodeni_db, mailtrain_api, *, dry_run=False, printer=print
):
    for team in Team.objects.exclude(nalodeni_newsletter_id=None).exclude(
        mailtrain_list_id=None
    ):
        printer(f"{team}")
        for sub in nalodeni_db.select_subscriptions(team.nalodeni_newsletter_id):
            email = sub[0] or sub[1]
            first_name = sub[2]
            last_name = sub[3]
            printer(f"   + {email}")
            if not dry_run:
                mailtrain_api.subscribe(
                    team.mailtrain_list_id,
                    email,
                    first_name,
                    last_name,
                    require_confirmation=False,
                )
