from django.db.models.signals import post_delete, post_save

from .models import Team, TeamMembership


def denormalize_person_district_or_region(sender, instance, **kwargs):
    if instance.role != TeamMembership.MEMBER:
        return

    if instance.team.type in [Team.KF, Team.KS_REGP]:
        instance.person.region = instance.team.parent
        instance.person.save_without_historical_record()

    elif instance.team.type in [Team.MF, Team.MS_REGP]:
        instance.person.district = instance.team.parent
        instance.person.save_without_historical_record()


def clean_person_district_or_region(sender, instance, **kwargs):
    if instance.role != TeamMembership.MEMBER:
        return

    if instance.team.type in [Team.KF, Team.KS_REGP]:
        instance.person.region = None
        instance.person.save_without_historical_record()

    elif instance.team.type in [Team.MF, Team.MS_REGP]:
        instance.person.district = None
        instance.person.save_without_historical_record()


post_save.connect(denormalize_person_district_or_region, sender=TeamMembership)
post_delete.connect(clean_person_district_or_region, sender=TeamMembership)
