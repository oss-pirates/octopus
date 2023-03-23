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
