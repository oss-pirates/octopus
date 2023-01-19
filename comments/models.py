import textwrap

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import admin
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from markdownx.models import MarkdownxField
from markdownx.utils import markdownify

from octopus.utils import Color
from organization.models import Team
from people.models import Person


class CommentBase(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="autor", on_delete=models.PROTECT
    )
    as_role = models.CharField("v roli", max_length=255)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    text = MarkdownxField("poznámka", help_text="podporuje Markdown")

    class Meta:
        abstract = True
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.author}: {self.text_preview()}"

    def save(self, *args, **kwargs):
        self.as_role = self.author.get_active_group().name
        super().save(*args, **kwargs)

    @admin.display(description="poznámka")
    def text_html(self):
        return mark_safe(markdownify(self.text))

    @admin.display(description="náhled poznámky")
    def text_preview(self):
        return textwrap.shorten(self.text, width=50, placeholder=" ...")

    @admin.display(description="autor")
    def author_info(self):
        return format_html(
            '{} <span style="color: #{};">({})</span>',
            self.author,
            Color.GREY,
            self.as_role,
        )


class Comment(CommentBase):
    """
    Model na komentáře.
    """

    object_id = models.PositiveIntegerField()
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    content_object = GenericForeignKey()

    text = MarkdownxField(
        "poznámka",
        help_text="Podporuje Markdown. Komentář lze změnit do 1h od odeslání.",
    )
    team = models.ForeignKey(
        Team,
        verbose_name="oblastní sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        verbose_name = "komentář"
        verbose_name_plural = "komentáře"

    def can_change(self, user):
        if self.author == user and self.as_role == self.author.get_active_group().name:
            past = now() - relativedelta(seconds=settings.COMMENT_EDIT_TIME)
            if self.created_at >= past:
                return True
        return False

    @admin.display(description="komentovaný objekt")
    def content_object_change_link(self):
        url = reverse(
            f"admin:{self.content_type.app_label}_{self.content_type.model}_change",
            args=(self.object_id,),
        )
        return format_html(
            '<a href="{}">{}: {}</a>', url, self.content_type.name, self.content_object
        )


class DatedNote(CommentBase):
    """
    Datované poznámky k osobám.
    """

    person = models.ForeignKey(Person, on_delete=models.PROTECT)
    date = models.DateField("datum")

    class Meta:
        verbose_name = "datovaná poznámka"
        verbose_name_plural = "datované poznámky"
        ordering = ("-date", "-created_at")

    def can_change(self, user):
        return (
            self.author == user and self.as_role == self.author.get_active_group().name
        )
