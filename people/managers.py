from django.db.models import QuerySet

from .search import person_simple_search


class PersonQuerySet(QuerySet):
    """
    To be used as Model Manager like:
        objects = PersonQuerySet.as_manager()
    """

    def simple_search(self, query_string, fields=None):
        return person_simple_search(self, query_string, fields)
