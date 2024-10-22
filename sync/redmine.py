from organization.models import Group, GroupMembership
from people.models import Person


def sync_user_ids_from_redmine(redmine_db, *, dry_run=False, printer=print):
    users = redmine_db.select_users()
    data = {u.login.lower(): u.id for u in users}

    for person in Person.objects.filter(
        username_clean__in=data.keys(), redmine_id=None
    ):
        redmine_id = data[person.username_clean]
        person.redmine_id = redmine_id
        printer(f"   + {redmine_id} for {person}")
        if not dry_run:
            person.save_without_historical_record()


def activate_members_and_supporters_in_redmine(
    redmine_db, redmine_api, *, dry_run=False, printer=print
):
    inactive_ids = redmine_db.select_inactive_users_ids()

    for person in Person.objects.filter(
        status__in=[
            Person.Status.MEMBER,
            Person.Status.SUSPENDED_MEMBER,
            Person.Status.SUPPORTER,
            Person.Status.SUSPENDED_SUPPORTER,
        ],
        redmine_id__in=inactive_ids,
    ):
        printer(f"   + {person.get_status_display()} | {person}")
        if not dry_run:
            redmine_api.activate_user(person.redmine_id)


def sync_group_members_to_redmine(
    redmine_db, redmine_api, *, dry_run=False, printer=print
):
    redmine_members = redmine_db.select_groups_users()

    groups = Group.objects.filter(sync_to_redmine=True).exclude(redmine_id=None)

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


def sync_group_names_to_redmine(
    redmine_db, redmine_api, *, dry_run=False, printer=print
):
    red_groups = redmine_db.select_groups()
    oct_groups = (
        Group.objects.exclude(redmine_id=None)
        .filter(sync_to_redmine=True)
        .values_list("redmine_id", "name")
    )

    names = dict(oct_groups)

    for id, name in red_groups:
        new_name = names.get(id, name)
        if name != new_name:
            printer(f"   + {id} | {name} -> {new_name}")
            if not dry_run:
                redmine_api.update_group_name(id, new_name)


def create_groups_in_redmine(redmine_api, *, dry_run=False, printer=print):
    for group in Group.objects.filter(redmine_id=None, sync_to_redmine=True):
        print(f"   + {group}")
        if not dry_run:
            red_group = redmine_api.create_group(name=group.name)
            group.redmine_id = red_group.id
            group.save()
