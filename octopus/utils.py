from django.conf import settings
from django.urls import reverse
from django.utils.html import format_html


class Color:
    GREEN = "009900"
    ORANGE = "EE8800"
    GREY = "888888"
    DARK_GREY = "333333"
    BLUE = "0000FF"
    PURPLE = "FF0088"
    RED = "AA0000"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class PersonLinkMixin:
    def person_link(self, obj):
        if obj.person:
            return format_html(
                '{} <a href="{}">{}</a>',
                obj.person.status_mark(),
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
