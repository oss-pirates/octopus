from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from django_jsonform.models.fields import ArrayField
from simple_history.models import HistoricalRecords

from .utils import make_email_account_password


class EmailDomain(models.Model):
    name = models.CharField("název", max_length=255, unique=True)
    is_active = models.BooleanField("aktivní", default=True)

    class Meta:
        verbose_name = "emailová doména"
        verbose_name_plural = "emailové domény"
        ordering = ("name",)


class EmailAccount(models.Model):
    class Type(models.TextChoices):
        ALIAS = "alias", "alias"
        MAILBOX = "mailbox", "schránka"

    type = models.CharField("typ", max_length=10, choices=Type.choices, db_index=True)
    email = models.EmailField("emailová adresa", max_length=255)
    password = models.CharField("heslo", max_length=255, null=True, blank=True)
    alias_targets = ArrayField(
        models.EmailField(max_length=255),
        verbose_name="cíle pro alias",
        null=True,
        blank=True,
    )
    has_smtp = models.BooleanField("SMTP přístup", default=False)
    is_auto = models.BooleanField("auto", default=False)
    is_active = models.BooleanField("aktivní", default=True)
    note = models.TextField("poznámka", null=True, blank=True)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    # generic relation for Person, Team, Group
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_type = models.ForeignKey(
        ContentType, null=True, blank=True, on_delete=models.PROTECT
    )
    content_object = GenericForeignKey("content_type", "object_id")

    history = HistoricalRecords()

    class Meta:
        verbose_name = "emailový účet"
        verbose_name_plural = "emailové účty"
        ordering = ("email",)
        constraints = [
            models.UniqueConstraint(
                fields=["email"],
                condition=models.Q(is_active=True),
                name="unique_active_email_accounts",
            )
        ]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        if self.type == EmailAccount.Type.MAILBOX:
            self.has_smtp = True

        if (
            self.type == EmailAccount.Type.MAILBOX or self.has_smtp
        ) and self.password is None:
            _, hash = make_email_account_password()
            self.password = hash

        super().save(*args, **kwargs)

    def reset_password(self):
        password, hash = make_email_account_password()
        self.password = hash
        self.save()
        return password
