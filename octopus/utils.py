from django.conf import settings
from django.urls import reverse
from django.utils.html import format_html

PERSON_SEARCH_FIELDS = [
    "official_first_name",
    "official_last_name",
    "display_first_name",
    "display_last_name",
    "registration_email",
    "username",
]
RELATED_PERSON_SEARCH_FIELDS = [f"person__{field}" for field in PERSON_SEARCH_FIELDS]


class Color:
    GREEN = "008800"
    ORANGE = "EE8800"
    GREY = "888888"
    DARK_GREY = "333333"
    BLUE = "0000AA"
    PURPLE = "FF0088"
    RED = "AA0000"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class PersonLinkMixin:
    def person_link(self, obj):
        if obj.person:
            return format_html(
                '<a href="{}">{}</a>',
                reverse("admin:people_person_change", args=(obj.person.id,)),
                obj.person,
            )
        return "-"

    person_link.short_description = "osoba"


class ColoredStatusMixin:
    def colored_status(self, obj):
        return format_html(
            '<span style="color: #{};">{}</span>',
            self.STATUS_COLORS[obj.status],
            obj.get_status_display(),
        )

    colored_status.short_description = "status"
    colored_status.admin_order_field = "status"
