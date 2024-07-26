import secrets
from datetime import date
from functools import partial

from django.conf import settings
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.urls import reverse
from django.utils.timezone import now

from notifications.models import EmailTemplate
from people.models import Person, PersonEvent


class Registration(models.Model):
    """
    Model na registrační proces.
    """

    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.CASCADE)
    next_step_token = models.CharField(
        max_length=255, unique=True, db_index=True, default=secrets.token_urlsafe
    )
    confirmation_token = models.CharField(
        max_length=255, unique=True, db_index=True, default=secrets.token_urlsafe
    )
    is_finished = models.BooleanField("dokončena", default=False)
    is_next_step_finished = models.BooleanField("druhý krok dokončen", default=False)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    finished_at = models.DateTimeField("datum potvrzení", null=True, blank=True)
    confirmation_sent_at = models.DateTimeField(
        "potvrzovací email odeslán", null=True, blank=True
    )
    subscribe_newsletter = models.BooleanField("newsletter", default=False)
    referer = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = "registrace"
        verbose_name_plural = "registrace"
        ordering = ("-created_at",)

    def send_confirmation_email(self):
        """
        Odešle email s tokenem pro potvrzení registrace
        """
        template = EmailTemplate.objects.get(
            type=EmailTemplate.Type.REGISTRATION_CONFIRMATION
        )
        confirmation_url = settings.ONBOARDING_URL + reverse(
            "onboarding:registration_next", kwargs={"token": self.confirmation_token}
        )
        body = template.render({"confirmation_url": confirmation_url})
        email = EmailMessage(
            subject=template.subject,
            body=body,
            from_email=settings.NOREPLY_FROM_EMAIL,
            to=[self.person.registration_email],
        )
        email.content_subtype = "html"

        if settings.SEND_ONBOARDING_EMAILS:
            status = email.send()
        else:
            status = 1

        self.confirmation_sent_at = now()
        self.save()

        return status == 1

    def finish(self, note=None):
        from sync.tasks import (  # NOQA circular imports
            create_forum_user,
            subscribe_newsletter,
            verify_email_in_keycloak,
        )

        self.is_finished = True
        self.finished_at = now()
        self.save()

        self.person.is_active = True
        self.person.sms_info = self.person.contact_by_koks
        self.person._change_reason = "aktivace po dokončení registrace"
        self.person.save()

        PersonEvent.objects.create(
            person=self.person,
            event=PersonEvent.Event.REGISTRATION,
            date=date.today(),
            is_auto=False,
            note=note,
        )

        transaction.on_commit(partial(verify_email_in_keycloak.delay, self.person.id))

        transaction.on_commit(partial(create_forum_user.delay, self.person.id))

        if self.subscribe_newsletter:
            transaction.on_commit(
                partial(
                    subscribe_newsletter.delay,
                    self.person.id,
                    settings.MAIN_MAILTRAIN_LIST_ID,
                    False,
                )
            )
            if self.person.region and self.person.region.mailtrain_list_id:
                transaction.on_commit(
                    partial(
                        subscribe_newsletter.delay,
                        self.person.id,
                        self.person.region.mailtrain_list_id,
                        False,
                    )
                )
