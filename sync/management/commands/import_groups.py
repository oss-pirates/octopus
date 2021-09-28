from django.core.management.base import BaseCommand
from django.utils.text import slugify

from organization.models import Team

from ...forumdb import ForumDB


class Command(BaseCommand):
    help = "Naimportuje info o skupinách z fóra"

    def handle(self, *args, **options):
        forum = ForumDB()

        forum_groups = forum.select_all_groups()

        groups = {}
        for group in forum_groups:
            groups[slugify(group.group_name)] = group.group_id

        for team in Team.objects.live().filter(
            type__in=[
                Team.PKS,
                Team.PMS,
                Team.KS_REGP,
                Team.MS_REGP,
                Team.REGP,
                Team.CF,
            ],
            forum_id=None,
        ):
            slug = slugify(team.name)
            if slug in groups:
                print(" + found", team)
                team.forum_id = groups[slug]
                team.save()
            else:
                print(" - miss ", team)

        for team in (
            Team.objects.live()
            .filter(type__in=[Team.KF, Team.MF], forum_id=None)
            .select_related("parent")
        ):
            slug = slugify(team.parent.name)
            if slug in groups:
                print(" + found", team)
                team.forum_id = groups[slug]
                team.save()
            else:
                print(" - miss ", team)
