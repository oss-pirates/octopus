from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from markdownx.models import MarkdownxField


class Comment(models.Model):
    """
    Model na komentáře.
    """

    object_id = models.PositiveIntegerField()
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    content_object = GenericForeignKey()

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="autor", on_delete=models.PROTECT
    )
    as_role = models.CharField("v roli", max_length=255)
    text = MarkdownxField("komentář")
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)

    def __str__(self):
        content = self.content.replace("\r", "").replace("\n", "")
        if len(content) > 30:
            return f"{self.author}: {content[:30]}..."
        return f"{self.author}: {content}"

    def save(self, *args, **kwargs):
        self.as_role = self.author.get_active_group().name
        super().save(*args, **kwargs)
