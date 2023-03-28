from people.models import Person


def sync_user_ids_from_codimd(codimd_db, *, dry_run=False, printer=print):
    users = codimd_db.select_users()
    data = {u.profileid: u.id for u in users}

    for person in Person.objects.filter(username_clean__in=data.keys(), codimd_id=None):
        codimd_id = data[person.username_clean]
        person.codimd_id = codimd_id
        printer(f"   + {codimd_id} for {person}")
        if not dry_run:
            person.save_without_historical_record()
