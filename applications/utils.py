import secrets
import uuid

from django.contrib import admin
from django.utils.html import format_html


def generate_secret_key():
    secret_key = 0
    for n in range(4):
        secret_key += 10**n * (secrets.randbelow(8) + 1)
    return secret_key


def application_scan_path(instance, filename):
    file_id = uuid.uuid4()
    extension = filename.split(".")[-1]
    return f"application_scan/person_{instance.person.id}/{file_id}.{extension}"


class DeactivateReactivateMixin:
    def deactivate(self, user):
        """
        Deaktivuje žádost.
        """
        if self.status != self.Status.NEW:
            raise ValueError("Deaktivovat lze pouze nová žádost.")

        self.status = self.Status.INACTIVE
        self._history_user = user
        self.save()

    def reactivate(self, user):
        """
        Reaktivuje žádost.
        """
        if self.status != self.Status.INACTIVE:
            raise ValueError("Reaktivovat lze pouze neaktivní žádost.")

        self.status = self.Status.NEW
        self._history_user = user
        self.save()


class ChangeLinkMixin:
    @admin.display(description="detail")
    def change_link(self):
        return format_html('<a href="{}">detail</a>', self.change_url())
