import secrets

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.mail import EmailMessage
from django.db import models
from django.utils.timezone import now

from notifications.models import EmailTemplate


def email_change_expiration():
    return now() + relativedelta(days=settings.EMAIL_CHANGE_EXPIRATION_DAYS)


class EmailChangeRequest(models.Model):
    """
    Požadavky na změnu emailu.

    `confirmation_url` je formátovací string kam se doplní token, např:
        http://pirati.cz/potvrdit/{}/
    """

    class Status(models.TextChoices):
        NEW = "new", "nový"
        DONE = "done", "vyřízený"
        EXPIRED = "expired", "expirovaný"
        CANCELLED = "cancelled", "zrušený"

    class Target(models.TextChoices):
        REGISTRATION_EMAIL = "registration_email", "registrační email"
        CONTACT_EMAIL = "contact_email", "kontaktní email"

    status = models.CharField(
        "status",
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    target = models.CharField(
        "cíl", max_length=30, choices=Target.choices, db_index=True
    )
    person = models.ForeignKey("people.Person", on_delete=models.CASCADE)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    expires_at = models.DateTimeField("expiruje", default=email_change_expiration)
    sent_at = models.DateTimeField("odesláno", null=True, blank=True)
    new_email = models.EmailField("nový email")
    token = models.CharField("token", max_length=255, default=secrets.token_urlsafe)
    confirmation_url = models.URLField("potvrzovací URL")

    class Meta:
        verbose_name = "změna emailu"
        verbose_name_plural = "změny emailů"
        ordering = ("-created_at",)

    def process(self):
        """
        Zpracuje změnu emailu
        """
        if self.status != EmailChangeRequest.Status.NEW:
            raise RuntimeError("Can process only new email change requests.")

        if self.target == EmailChangeRequest.Target.REGISTRATION_EMAIL:
            raise NotImplementedError()

        if self.target == EmailChangeRequest.Target.CONTACT_EMAIL:
            self.person.contact_email = self.new_email
            self.person._change_reason = "změna kontaktního emailu"
            self.person.save()

        self.status = EmailChangeRequest.Status.DONE
        self.save()

        for change in EmailChangeRequest.objects.filter(
            person=self.person, target=self.target, status=EmailChangeRequest.Status.NEW
        ):
            change.status = EmailChangeRequest.Status.CANCELLED
            change.save()

    def send(self):
        """
        Odešle email s tokenem pro změnu
        """
        template = EmailTemplate.objects.get(
            type=EmailTemplate.Type.EMAIL_CHANGE_REQUEST
        )
        body = template.render(
            {"confirmation_url": self.confirmation_url.format(self.token)}
        )
        email = EmailMessage(
            subject=template.subject,
            body=body,
            from_email=settings.NOREPLY_FROM_EMAIL,
            to=[self.new_email],
        )
        if template.format == EmailTemplate.Format.HTML:
            email.content_subtype = "html"

        if settings.SEND_ONBOARDING_EMAILS:
            status = email.send()
        else:
            status = 1

        self.sent_at = now()
        self.expires_at = email_change_expiration()
        self.save()

        return status == 1
