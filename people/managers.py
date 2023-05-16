from django.db.models import QuerySet

from .search import person_search


class PersonQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = PersonQuerySet.as_manager()
    """

    def search(self, query_string, fields=None):
        return person_search(self, query_string, fields)

    def active(self):
        """Filters active people"""
        return self.filter(is_active=True)

    def members(self):
        """Filters members"""
        return self.filter(status=self.model.Status.MEMBER)

    def supporters(self):
        """Filters members"""
        return self.filter(status=self.model.Status.SUPPORTER)

    def members_like(self):
        """Filters members and suspended members"""
        return self.filter(
            status__in=[self.model.Status.MEMBER, self.model.Status.SUSPENDED_MEMBER]
        )

    def supporters_like(self):
        """Filters supporters and suspended supporters"""
        return self.filter(
            status__in=[
                self.model.Status.SUPPORTER,
                self.model.Status.SUSPENDED_SUPPORTER,
            ]
        )

    def visible_in_directory(self):
        """Filters people publicly visible in directory"""
        return self.filter(
            status__in=[
                self.model.Status.MEMBER,
                self.model.Status.SUSPENDED_MEMBER,
                self.model.Status.SUPPORTER,
                self.model.Status.SUSPENDED_SUPPORTER,
            ]
        )
