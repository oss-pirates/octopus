import secrets

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import models
from django.template import engines
from django.utils.timezone import now
from markdownx.utils import markdownify
from simple_history.models import HistoricalRecords

from shared.utils import make_smtp_password


class EmailTemplate(models.Model):
    """
    Template pro notifikační emaily.
    """

    class Type(models.TextChoices):
        PAYMENT_NOTIFICATION = (
            "payment_notification",
            "notifikace blížící se splatnosti příspěvku pro člena",
        )
        PAYMENT_REMINDER = "payment_reminder", "upomínka platby příspěvku pro člena"
        PAYMENT_REPEATED = (
            "payment_repeated",
            "oznámení opakované platby příspěvku pro člena",
        )
        OVERDUE_PAYMENTS_TO_AO = (
            "overdue_payments_to_ao",
            "upozornění na členy s příspěvkem po splatnosti pro AO",
        )
        OVERDUE_PAYMENTS_TO_KOKS = (
            "overdue_payments_to_koks",
            "upozornění na členy s příspěvkem po splatnosti pro KoKs",
        )
        OVERDUE_PAYMENTS_TO_POS = (
            "overdue_payments_to_pos",
            "upozornění na členy s příspěvkem po splatnosti pro POS",
        )
        MEMBERSHIP_SUSPENSION = (
            "membership_suspension",
            "oznámení o pozastavení členství (po nezaplacení)",
        )
        MEMBERSHIP_SUSPENSION_END = (
            "membership_suspension_end",
            "oznámení o obnovení členství (po zaplacení)",
        )
        EMAIL_CHANGE_REQUEST = (
            "email_change_request",
            "požadavek na změnu emailové adresy",
        )
        APPLICATIONS_SUMMARY_TO_KOKS = (
            "applications_summary_to_koks",
            "přehled žádostí pro KoKs",
        )
        APPLICATIONS_SUMMARY_TO_POS = (
            "applications_summary_to_pos",
            "přehled žádostí pro POS",
        )
        MEMBERSHIP_BEGIN = "membership_begin", "uvítací email pro nové členy"
        SUPPORTER_BEGIN = "supporter_begin", "uvítací email pro nové RegP"
        REGISTRATION_CONFIRMATION = "registration_confirmation", "potvrzení registrace"

    class Format(models.TextChoices):
        HTML = "html", "HTML"
        TEXT = "text", "prostý text"
        MARKDOWN = "markdown", "Markdown"

    type = models.CharField("typ", max_length=30, choices=Type.choices, unique=True)
    format = models.CharField(
        "formát", max_length=10, choices=Format.choices, default=Format.TEXT
    )
    subject = models.CharField("předmět", max_length=255)
    body = models.TextField("obsah")

    history = HistoricalRecords()

    class Meta:
        verbose_name = "šablona emailu"
        verbose_name_plural = "šablony emailů"

    def __str__(self):
        return self.get_type_display()

    def render(self, context=None):
        django_engine = engines["django"]
        if self.format == EmailTemplate.Format.MARKDOWN:
            template = django_engine.from_string(markdownify(self.body))
        else:
            template = django_engine.from_string(self.body)
        return template.render(context)


class Notification(models.Model):
    class Type(models.TextChoices):
        EMAIL = "email", "email"

    type = models.CharField(
        "typ", max_length=20, choices=Type.choices, default=Type.EMAIL, db_index=True
    )
    created_at = models.DateTimeField("vytvořena", auto_now_add=True)
    sent_at = models.DateTimeField("odeslána", null=True, blank=True)
    body = models.TextField("obsah")
    subject = models.CharField("předmět", max_length=255, null=True, blank=True)
    recipient = models.CharField("příjemce", max_length=255, null=True, blank=True)
    copy_recipient = models.CharField(
        "příjemce kopie", max_length=255, null=True, blank=True
    )
    hidden_recipient = models.CharField(
        "příjemce skryté kopie", max_length=255, null=True, blank=True
    )
    is_html = models.BooleanField("formát HTML", default=False)
    mark = models.CharField("systémová značka", max_length=255, null=True, blank=True)
    person = models.ForeignKey(
        "people.Person",
        verbose_name="osoba",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    team = models.ForeignKey(
        "organization.Team",
        verbose_name="tým",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "notifikace"
        verbose_name_plural = "notifikace"
        ordering = ("-created_at",)

    def __str__(self):
        target = self.person or self.team or self.recipient or self.hidden_recipient
        return f"'{self.subject}' pro '{target}'"

    def send(self):
        """
        Returns True on success.
        """
        if self.type == Notification.Type.EMAIL:
            success = self._send_email()
            if success:
                self.sent_at = now()
                self.save()
            return success
        raise NotImplementedError()

    def _send_email(self):
        msg = EmailMessage(
            subject=self.subject,
            body=self.body,
            to=self.recipient.split(",") if self.recipient else [],
            cc=self.copy_recipient.split(",") if self.copy_recipient else [],
            bcc=self.hidden_recipient.split(",") if self.hidden_recipient else [],
        )
        if self.is_html:
            msg.content_subtype = "html"
        if settings.SEND_NOTIFICATIONS:
            status = msg.send()
            return status == 1
        return True


class EmailAccount(models.Model):
    email = models.CharField("emailová adresa", max_length=255, unique=True)
    smtp_password = models.CharField(
        "SMTP heslo", max_length=255, default=secrets.token_urlsafe
    )

    class Meta:
        verbose_name = "emailový účet"
        verbose_name_plural = "emailové účty"
        ordering = ("email",)

    def __str__(self):
        return self.email

    def reset_smtp_password(self):
        password, hash = make_smtp_password()
        self.smtp_password = hash
        self.save()
        return password
