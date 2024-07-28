from people.models import Person


def sync_user_ids_from_redmine(redmine_db, *, dry_run=False, printer=print):
    users = redmine_db.select_users_with_sso_id()
    data = {u.sso_u_id: u.id for u in users}

    for person in Person.objects.filter(keycloak_id__in=data.keys(), redmine_id=None):
        redmine_id = data[person.keycloak_id]
        person.redmine_id = redmine_id
        printer(f"   + {redmine_id} for {person}")
        if not dry_run:
            person.save_without_historical_record()
