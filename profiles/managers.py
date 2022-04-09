from django.db.models import QuerySet


class ProfileQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = ProfileQuerySet.as_manager()
    """

    def live(self):
        return self.filter(is_deleted=False)
