from django.conf import settings
from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from markdownx.utils import markdownify

from .utils import Color


class News(models.Model):
    """
    Novinky na úvodní stránku
    """

    date = models.DateField("datum")
    text = models.TextField("text", help_text="formát Markdown")
    show_on_dashboard = models.BooleanField("zobrazit na nástěnce", default=True)

    class Meta:
        verbose_name = "novinka"
        verbose_name_plural = "novinky"
        ordering = ("-date", "id")

    def __str__(self):
        return f"Novinka #{self.id} z {self.date}"

    @admin.display(description="text")
    def text_html(self):
        return mark_safe(markdownify(self.text))


class UserAsRoleMixin(models.Model):
    """
    Mixin modelu pro záznam uživatele a jeho role.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="uživatel", on_delete=models.PROTECT
    )
    as_role = models.CharField("v roli", max_length=255)

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        group = self.user.get_active_group()
        if group:
            self.as_role = group.name
        super().save(*args, **kwargs)

    @admin.display(description="uživatel")
    def user_info(self):
        return format_html(
            '{} <span style="color: #{};">({})</span>',
            self.user,
            Color.GREY,
            self.as_role or "",
        )
