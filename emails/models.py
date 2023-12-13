from itertools import combinations

from django.conf import settings
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from django_jsonform.models.fields import ArrayField
from simple_history.models import HistoricalRecords

from shared.utils import FieldChangeMixin

from .utils import make_email_account_password, make_pirate_email

NO_REPLY_TARGETS = ["no-reply"]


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


class EmailAccount(FieldChangeMixin, models.Model):
    class Type(models.TextChoices):
        ALIAS = "alias", "alias"
        MAILBOX = "mailbox", "schránka"
        SENDER = "sender", "odesílací"

    domain = models.ForeignKey(
        EmailDomain, on_delete=models.PROTECT, verbose_name="doména"
    )
    type = models.CharField("typ", max_length=10, choices=Type.choices, db_index=True)
    email = models.EmailField("emailová adresa", max_length=255)
    password = models.CharField("heslo", max_length=255, null=True, blank=True)
    alias_targets = ArrayField(
        models.EmailField(max_length=255, blank=True),
        verbose_name="cíle pro alias",
        null=True,
        blank=True,
    )
    has_smtp = models.BooleanField("SMTP přístup", default=False)
    is_auto = models.BooleanField("auto", default=False)
    is_active = models.BooleanField("aktivní", default=True)
    is_system = models.BooleanField("manuální účet", default=False)
    is_restricted = models.BooleanField("spravuje TO", default=False)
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
    account = models.ForeignKey(
        "self",
        verbose_name="emailový účet",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="child_accounts",
    )
    maildir = models.CharField("maildir", max_length=255, null=True, blank=True)
    allowed_send_as = ArrayField(
        models.EmailField(max_length=255, blank=True),
        verbose_name="může za mě odesílat",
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

        if not self.domain_id:
            domain_name = self.email.split("@")[1]
            try:
                self.domain = EmailDomain.objects.get(name=domain_name)
            except EmailDomain.DoesNotExist:
                raise ValueError("Unknown email domain.")

        if (
            self.type != EmailAccount.Type.SENDER
            and self.alias_targets == NO_REPLY_TARGETS
        ):
            self.alias_targets = None

        if self.type == EmailAccount.Type.MAILBOX:
            self.has_smtp = True
            self.alias_targets = None

            if self.account:
                raise ValueError("Can't create malibox for another email account.")

        if self.type == EmailAccount.Type.SENDER:
            self.has_smtp = True
            self.alias_targets = NO_REPLY_TARGETS

            if self.account:
                raise ValueError("Can't create sender account for email account.")

            if self.person:
                raise ValueError("Can't create sender account for person.")

            if self.group:
                raise ValueError("Can't create sender account for group.")

        if (
            self.type == EmailAccount.Type.MAILBOX or self.has_smtp
        ) and self.password is None:
            _, hash = make_email_account_password()
            self.password = hash

        if self.type == EmailAccount.Type.ALIAS:
            if self.person:
                self.alias_targets = [self.person.registration_email]

            if self.group:
                if self.is_active:
                    self.refresh_group_alias_targets(save=False)
                else:
                    self.alias_targets = None

            if self.account:
                self.alias_targets = [self.account.email]

        if any(
            a and b
            for a, b in combinations(
                (self.person, self.group, self.is_system, self.account), 2
            )
        ):
            raise ValueError("Pick only one of person, group, account or is_system.")

        super().save(*args, **kwargs)

        if self.type == EmailAccount.Type.MAILBOX:
            expected_maildir = f"{self.domain.name}/{self.id}"
            if self.maildir != expected_maildir:
                self.maildir = expected_maildir
                self.save()

        # denormalize alias_targets in child accounts
        if self.field_has_changed("email"):
            for acc in self.child_accounts.all():
                acc.save()

        # denormalize pirate_email in person
        if self.person:
            if (self.person.pirate_email != self.email) or not self.is_active:
                self.person.update_pirate_email()

    @property
    def is_for_person(self):
        return self.person_id is not None

    @property
    def is_for_group(self):
        return self.group_id is not None

    @property
    def is_for_account(self):
        return self.account is not None

    def reset_password(self):
        password, hash = make_email_account_password()
        self.password = hash
        self._change_reason = "reset hesla na SMTP"
        self.save()

        # TODO remove after migration to email accounts
        if self.person:
            if self.email == make_pirate_email(self.person):
                self.person.smtp_password = hash
                self.person.can_use_smtp = True
                self.person._change_reason = "reset hesla na SMTP"
                self.person.save()

        return password

    def refresh_group_alias_targets(self, save=True):
        if self.type == EmailAccount.Type.ALIAS:
            emails = self.group.memberships.values_list(
                "person__pirate_email", "person__registration_email"
            )
            emails = [pir or reg for pir, reg in emails]
            if not emails:
                emails = [settings.EMPTY_ALIAS_EMAIL]

            if set(emails) != set(self.alias_targets or []):
                self.alias_targets = emails

                if save:
                    self._change_reason = "update cílů pro alias"
                    self.save()

    @admin.display(description="název")
    def change_link(self):
        url = reverse("admin:emails_emailaccount_change", args=(self.id,))
        return format_html('<a href="{}">{}</a>', url, self.email)
