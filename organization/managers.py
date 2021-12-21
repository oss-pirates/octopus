from datetime import date

from django.db.models import Q, QuerySet


class TeamQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = TeamQuerySet.as_manager()
    """

    def live(self):
        return self.filter(is_terminated=False)


class TeamMembershipQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = TeamMembershipQuerySet.as_manager()
    """

    def suspended(self):
        return self.filter(is_suspended=True)

    def not_suspended(self):
        return self.filter(is_suspended=False)

    def active(self, when=None):
        if when is None:
            when = date.today()
        return self.filter(
            (Q(started_at=None) | Q(started_at__lte=when))
            & (Q(ended_at=None) | Q(ended_at__gte=when))
        )

    def not_active(self):
        when = date.today()
        return self.filter(Q(started_at__gt=when) | Q(ended_at__lt=when))


class GroupMembershipQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = GroupMembershipQuerySet.as_manager()
    """

    def active(self, when=None):
        if when is None:
            when = date.today()
        return self.filter(
            (Q(started_at=None) | Q(started_at__lte=when))
            & (Q(ended_at=None) | Q(ended_at__gte=when))
        )

    def not_active(self):
        when = date.today()
        return self.filter(Q(started_at__gt=when) | Q(ended_at__lt=when))
