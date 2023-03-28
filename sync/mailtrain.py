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
