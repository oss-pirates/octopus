from django.db import models
from markdownx.models import MarkdownxField

from octopus.models import UserAsRoleMixin


class Message(UserAsRoleMixin):
    """
    Hromadné zprávy pro osoby
    """

    # meta
    created_at = models.DateTimeField("vytvořena", auto_now_add=True)
    sent_at = models.DateTimeField("odeslána", null=True, blank=True)
    # channels
    by_email = models.BooleanField("do emailu", default=False)
    by_zulip = models.BooleanField("do Zulipu", default=False)
    # content
    subject = models.CharField("předmět", max_length=255, null=True, blank=True)
    body = MarkdownxField("obsah", help_text="podporuje Markdown")
    # targets
    people = models.ManyToManyField(
        "people.Person", verbose_name="osoby", related_name="+"
    )
    teams = models.ManyToManyField(
        "organization.Team", verbose_name="týmy", related_name="+"
    )
    groups = models.ManyToManyField(
        "organization.Group", verbose_name="skupiny", related_name="+"
    )
    recipients = models.ManyToManyField(
        "people.Person", verbose_name="všichni příjemci"
    )

    class Meta:
        verbose_name = "zpráva"
        verbose_name_plural = "zprávy"
        ordering = ("-created_at",)
