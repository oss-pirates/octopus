from django.conf import settings
from django.urls import reverse
from django.utils.html import format_html


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class PersonLinkMixin:
    def person_link(self, obj):
        return format_html(
            '<a href="{}">{}</a>',
            reverse("admin:people_person_change", args=(obj.person.id,)),
            obj.person,
        )

    person_link.short_description = "osoba"
