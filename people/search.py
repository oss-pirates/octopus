from functools import partial

from shared.search import search

PERSON_SEARCH_FIELDS = (
    "official_first_name",
    "official_last_name",
    "display_first_name",
    "display_last_name",
    "registration_email",
    "username",
    "forum_id",
    "keycloak_id",
)
PERSON_EXACT_SEARCH_FIELDS = ("forum_id", "keycloak_id")

RELATED_PERSON_SEARCH_FIELDS = [f"person__{field}" for field in PERSON_SEARCH_FIELDS]
RELATED_PERSON_EXACT_SEARCH_FIELDS = [
    f"person__{field}" for field in PERSON_EXACT_SEARCH_FIELDS
]

person_search = partial(
    search, fields=PERSON_SEARCH_FIELDS, exact_fields=PERSON_EXACT_SEARCH_FIELDS
)

related_person_search = partial(
    search,
    fields=RELATED_PERSON_SEARCH_FIELDS,
    exact_fields=RELATED_PERSON_EXACT_SEARCH_FIELDS,
)
