from functools import reduce
from operator import and_, or_

from django.db.models import CharField, Q
from django.db.models.functions import Cast

# used in ModelAdmin.search_fields
PERSON_SEARCH_FIELDS = (
    "official_first_name",
    "official_last_name",
    "display_first_name",
    "display_last_name",
    "registration_email",
    "username",
    "forum_id__exact",
)

# used in ModelAdmin.search_fields
RELATED_PERSON_SEARCH_FIELDS = [f"person__{field}" for field in PERSON_SEARCH_FIELDS]

# default search fields for person_simple_search
DEFAULT_SEARCH_FIELDS = (
    "official_first_name",
    "official_last_name",
    "display_first_name",
    "display_last_name",
    "registration_email",
    "username",
    "forum_id",
)

# fields that are compared exactly and casted to string
EXACT_STRING_CAST_FIELDS = ("forum_id",)


def _lookup(field):
    if field in EXACT_STRING_CAST_FIELDS:
        return f"{field}_as_char"
    return f"{field}__unaccent__icontains"


def person_simple_search(qs, query_string, fields=None):
    fields = fields or DEFAULT_SEARCH_FIELDS

    for field in fields:
        if field in EXACT_STRING_CAST_FIELDS:
            name = _lookup(field)
            qs = qs.annotate(**{name: Cast(field, CharField())})

    words = str(query_string).split(" ")
    condition = reduce(
        and_,
        (
            reduce(or_, (Q(**{_lookup(field): word}) for field in fields))
            for word in words
        ),
    )

    return qs.filter(condition)
