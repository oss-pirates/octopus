from operator import itemgetter

from organization.models import Group, GroupMembership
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


def sync_group_ids_from_redmine(redmine_db, *, dry_run=False, printer=print):
    groups = redmine_db.select_groups()
    known_ids = Group.objects.exclude(redmine_id=None).values_list(
        "redmine_id", flat=True
    )
    data = [(g.id, g.lastname) for g in groups if g.id not in known_ids]
    data.sort(key=itemgetter(1))

    mappings = redmine_db.select_group_mappings()
    mappings = {m.group_id: m.variable for m in mappings}

    for redmine_id, name in data:
        orig_name = name

        if not name.startswith("f~"):
            try:
                name = mappings[redmine_id]
                printer(f"   - MAPPINGS found {redmine_id}: {orig_name} aka {name}")
            except:
                printer(f"   - MAPPINGS missing {redmine_id}: {orig_name}")
                continue

        if name.startswith("f~"):
            rejman_code = name[2:]
            group = Group.objects.filter(rejman_code=rejman_code).first()
        else:
            group = None

        if not group and name.startswith("f~_group_"):
            forum_id = int(name[9:])
            group = Group.objects.filter(forum_id=forum_id).first()

            if group and group.redmine_id:
                print(
                    f"   - DUPLICATE {redmine_id}: {name} of {group.redmine_id}: {group.rejman_code} | {group}"
                )
                continue

        if group:
            printer(f"   + {redmine_id} for {group}")
            if not dry_run:
                group.redmine_id = redmine_id
                group.sync_to_redmine = True
                group.save()
        else:
            printer(f"   . not found {redmine_id}: {name}")


def sync_group_members_to_redmine(
    redmine_db, redmine_api, *, dry_run=False, printer=print
):
    redmine_members = redmine_db.select_groups_users()

    groups = (
        Group.objects.filter(sync_to_redmine=True)
        .exclude(redmine_id=None)
        .filter(id=941)
    )

    all_members = (
        GroupMembership.objects.filter(group__sync_to_redmine=True)
        .exclude(group__redmine_id=None)
        .exclude(person__redmine_id=None)
        .values_list("group__redmine_id", "person__redmine_id")
    )

    for group in groups:
        red_mem = {u for id, u in redmine_members if id == group.redmine_id}
        oct_mem = {u for id, u in all_members if id == group.redmine_id}

        if red_mem != oct_mem:
            printer(f"  . {group}")

            missing = oct_mem - red_mem
            if missing:
                printer(f"    + {missing}")

            orphaned = red_mem - oct_mem
            if orphaned:
                printer(f"    - {orphaned}")

            if not dry_run:
                redmine_api.update_group_users(group.redmine_id, list(oct_mem))
