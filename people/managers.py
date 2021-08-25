from django.db.models import QuerySet

from .search import person_search


class PersonQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = PersonQuerySet.as_manager()
    """

    def search(self, query_string, fields=None):
        return person_search(self, query_string, fields)

    def members(self):
        """Filters members"""
        return self.filter(status=self.model.MEMBER)

    def supporters(self):
        """Filters members"""
        return self.filter(status=self.model.SUPPORTER)

    def members_like(self):
        """Filters members and suspended members"""
        return self.filter(status__in=[self.model.MEMBER, self.model.SUSPENDED_MEMBER])

    def supporters_like(self):
        """Filters supporters and suspended supporters"""
        return self.filter(
            status__in=[self.model.SUPPORTER, self.model.SUSPENDED_SUPPORTER]
        )
