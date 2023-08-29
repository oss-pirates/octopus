from django.conf import settings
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

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.name = self.name.lower()
        super().save(*args, **kwargs)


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
    is_empty = models.BooleanField("prázdný", default=False)
    quota = models.BigIntegerField("kvóta", default=settings.DEFAULT_MAILBOX_QUOTA)
    note = models.TextField("poznámka", null=True, blank=True)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    person = models.ForeignKey(
        "people.Person",
        verbose_name="osoba",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )
    group = models.ForeignKey(
        "organization.Group",
        verbose_name="skupina",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )
    maildir = models.CharField("maildir", max_length=255, null=True, blank=True)
    allowed_send_as = ArrayField(
        models.EmailField(max_length=255),
        verbose_name="může odesílat jako",
        null=True,
        blank=True,
    )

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
        self.email = self.email.lower()

        if self.type == EmailAccount.Type.MAILBOX:
            self.has_smtp = True
            self.alias_targets = None

        if (
            self.type == EmailAccount.Type.MAILBOX or self.has_smtp
        ) and self.password is None:
            _, hash = make_email_account_password()
            self.password = hash

        if self.type == EmailAccount.Type.ALIAS:
            if self.person:
                self.alias_targets = [self.person.registration_email]
            if self.group:
                self.alias_targets = list(
                    self.group.memberships.values_list(
                        "person__registration_email", flat=True
                    )
                )

        super().save(*args, **kwargs)

        if self.type == EmailAccount.Type.MAILBOX and not self.maildir:
            if self.is_empty:
                self.maildir = "/dev/null"
            else:
                self.maildir = f"mailbox/{self.id}"
            self.save()

    def reset_password(self):
        password, hash = make_email_account_password()
        self.password = hash
        self.save()
        return password
