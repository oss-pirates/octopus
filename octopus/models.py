from django.contrib import admin
from django.db import models
from django.utils.safestring import mark_safe
from markdownx.utils import markdownify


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
