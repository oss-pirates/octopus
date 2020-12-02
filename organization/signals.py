from django.db.models.signals import post_delete, post_save

from .models import Team, TeamMembership


def team_membership_saved(sender, instance, **kwargs):
    if instance.role != TeamMembership.MEMBER:
        return

    if instance.team.type in [Team.KF, Team.REGP]:
        instance.person.region = instance.team.parent
        instance.person.save_without_historical_record()

    elif instance.team.type == Team.MF:
        instance.person.district = instance.team.parent
        instance.person.save_without_historical_record()


def team_membership_deleted(sender, instance, **kwargs):
    if instance.role != TeamMembership.MEMBER:
        return

    if instance.team.type in [Team.KF, Team.REGP]:
        instance.person.region = None
        instance.person.save_without_historical_record()

    elif instance.team.type == Team.MF:
        instance.person.district = None
        instance.person.save_without_historical_record()


post_save.connect(team_membership_saved, sender=TeamMembership)
post_delete.connect(team_membership_deleted, sender=TeamMembership)
