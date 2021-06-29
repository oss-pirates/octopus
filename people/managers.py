from django.db.models import QuerySet

from .search import person_search


class PersonQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = PersonQuerySet.as_manager()
    """

    def search(self, query_string, fields=None):
        return person_search(self, query_string, fields)
