from functools import reduce
from operator import and_, or_

from django.db.models import CharField, Q
from django.db.models.functions import Cast


def _lookup(field, exact_fields=tuple()):
    if field in exact_fields:
        return f"{field}_as_char"
    return f"{field}__unaccent__icontains"


def search(qs, query_string, fields=tuple(), exact_fields=tuple()):
    """
    Provede icontains search se zohledněním diakritiky na `fields`. Pokud jsou
    zadané i `exact_fields`, tak na ty se provede exact match.
    """
    # cast exact_fields as char
    for field in fields:
        if field in exact_fields:
            name = _lookup(field, exact_fields)
            qs = qs.annotate(**{name: Cast(field, CharField())})

    words = str(query_string).split(" ")
    condition = reduce(
        and_,
        (
            reduce(or_, (Q(**{_lookup(field, exact_fields): word}) for field in fields))
            for word in words
        ),
    )

    return qs.filter(condition)
