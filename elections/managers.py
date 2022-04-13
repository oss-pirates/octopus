from django.db.models import QuerySet


class ElectionPartyQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = ElectionPartyQuerySet.as_manager()
    """

    def available(self):
        return self.filter(is_terminated=False, is_blocked=False)
