from people.models import PersonActionLog
from sync.process import update_username_in_other_systems


def change_username(
    person, new_username, user, change_reason=None, *, update_in_systems=True
):
    log = PersonActionLog(user=user, person=person, username=new_username)
    log.copy_person_info(person)
    log.previous_username = person.username

    person.username = new_username
    person._change_reason = change_reason or ""
    person.save()

    log.save()

    if update_in_systems:
        update_username_in_other_systems(person)
