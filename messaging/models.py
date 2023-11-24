from django.conf import settings
from django.contrib import admin
from django.core.mail import EmailMessage
from django.db import models
from django.db.models import Q, Subquery
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from markdown import markdown
from simple_history.models import HistoricalRecords

from octopus.models import UserAsRoleMixin
from people.models import Person


class Message(UserAsRoleMixin):
    """
    Hromadné zprávy pro osoby
    """

    # meta
    created_at = models.DateTimeField("vytvořena", auto_now_add=True)
    sent_at = models.DateTimeField("odeslána", null=True, blank=True)
    is_private = models.BooleanField(
        "důvěrná",
        default=False,
        help_text="v Chobotnici ji vidí jen autor (a KK, AO a TO)",
    )
    # channels
    by_email = models.BooleanField(
        "e-mailem",
        default=False,
        help_text="přijde osobě na kontaktní nebo pirátský nebo registrační email",
    )
    by_zulip = models.BooleanField(
        "přímou zprávou v Zulipu",
        default=False,
        help_text="přijde osobě přímou (soukromou) zprávou v Zulipu (pokud má Zulip)",
    )
    by_team_zulip = models.BooleanField(
        "týmovým kanálem v Zulipu",
        default=False,
        help_text="přijde do týmového Zulip kanálu (pokud má tým vyplněn Zulip kanál)",
    )
    # content
    subject = models.CharField("předmět", max_length=255)
    body = models.TextField("obsah")
    user_as_email_sender = models.BooleanField(
        "E-mail poslat mým jménem",
        default=False,
        help_text="pokud není zvoleno, e-maily přijdou od odesílatele „Zprávy od Pirátů“",
    )
    # targets
    people = models.ManyToManyField(
        "people.Person",
        verbose_name="osoby",
        related_name="message_targets",
        related_query_name="message_target",
        blank=True,
    )
    teams = models.ManyToManyField(
        "organization.Team", verbose_name="týmy", related_name="+", blank=True
    )
    groups = models.ManyToManyField(
        "organization.Group", verbose_name="skupiny", related_name="+", blank=True
    )
    person_recipients = models.ManyToManyField(
        "people.Person",
        verbose_name="příjemci osoby",
        blank=True,
        through="MessagePersonRecipient",
    )
    team_recipients = models.ManyToManyField(
        "organization.Team",
        verbose_name="příjemci týmy",
        blank=True,
        through="MessageTeamRecipient",
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "zpráva"
        verbose_name_plural = "zprávy"
        ordering = ("-created_at",)
        permissions = [
            ("view_all_messages", "Vidí všechny zprávy"),
        ]

    def __str__(self):
        return self.subject

    @property
    def is_sent(self):
        return self.sent_at is not None

    def get_person_recipients(self):
        if self.is_sent:
            return self.person_recipients.all()

        condition = Q(message_target=self)

        for team in self.teams.all():
            condition |= Q(
                id__in=Subquery(
                    team.memberships.active().not_suspended().values("person_id")
                )
            )

        for group in self.groups.all():
            condition |= Q(id__in=Subquery(group.memberships.all().values("person_id")))

        return Person.objects.filter(condition)

    def has_any_recipient(self):
        person_recipients = self.get_person_recipients()

        if self.by_email and person_recipients.count() > 0:
            return True

        if self.by_zulip and person_recipients.exclude(zulip_id=None).count() > 0:
            return True

        if self.by_team_zulip and self.teams.exclude(zulip_id=None).count() > 0:
            return True

        return False

    def send(self):
        from .tasks import send_message  # NOQA circular import

        if self.is_sent:
            return

        if not self.has_any_recipient():
            raise ValueError(f"No recipients for Message ID {self.id}: {self}")

        self.person_recipients.set(self.get_person_recipients())
        self.team_recipients.set(self.teams.all())

        self.sent_at = now()
        self.save()

        if settings.SEND_MESSAGES:
            send_message.delay(self.id)

    def body_html(self):
        content = markdown(self.body, extensions=["nl2br", "sane_lists", "tables"])
        content = content.replace(
            "<table>", '<table cellpadding="3" cellspacing="0" border="1">'
        )
        return content

    def make_email_message(self, person, subject_postfix=None):
        if subject_postfix:
            subject = f"{self.subject} {subject_postfix}"
        else:
            subject = self.subject

        if self.user_as_email_sender:
            from_email = (
                f"{self.user.person.display_name} <{settings.MESSAGES_FROM_EMAIL}>"
            )
        else:
            from_email = (
                f"{settings.MESSAGES_FROM_NAME} <{settings.MESSAGES_FROM_EMAIL}>"
            )

        reply_to_address = (
            self.user.person.pirate_email or self.user.person.first_available_email
        )

        email = EmailMessage(
            subject=subject,
            body=self.body_html(),
            from_email=from_email,
            to=[person.first_available_email],
            reply_to=[reply_to_address],
        )
        email.content_subtype = "html"
        return email

    @property
    def body_with_subject_and_user(self):
        return f"*Předmět:* **{self.subject}**\n*Zpráva od: {self.user.person.display_name}*\n----\n{self.body}\n----\n"

    @admin.display(description="obsah")
    def body_preview(self):
        return mark_safe('<div class="markdown-preview">' + self.body_html() + "</div>")

    @admin.display(description="osoby")
    def recipients_info(self):
        recipients = self.get_person_recipients()
        count = recipients.count()
        zulip_count = recipients.exclude(zulip_id=None).count()
        zulip_ratio = round(zulip_count / count * 100) if count else 0

        msg_email = "e-maily: {}"
        if not self.by_email:
            msg_email = f"<s>{msg_email}</s>"

        msg_zulip = (
            'přímé zprávy v Zulipu: {} <span style="color: #888888">({} %)</span>'
        )
        if not self.by_zulip:
            msg_zulip = f"<s>{msg_zulip}</s>"

        return format_html(
            f"<p>{msg_email}<br>{msg_zulip}</p>", count, zulip_count, zulip_ratio
        )

    @admin.display(description="týmové kanály v Zulipu")
    def recipient_teams_info(self):
        links = set()
        for team in self.teams.exclude(zulip_id=None):
            links.add(team.zulip_id_link())
        value = ", ".join(sorted(links))
        if self.by_team_zulip:
            return mark_safe(value)
        return mark_safe(f"<s>{value}</s>")


class MessagePersonRecipient(models.Model):
    message = models.ForeignKey(
        Message, on_delete=models.PROTECT, verbose_name="zpráva"
    )
    person = models.ForeignKey(
        "people.Person", on_delete=models.CASCADE, verbose_name="osoba"
    )
    sent_by_email = models.BooleanField("posláno e-mailem", default=False)
    sent_by_zulip = models.BooleanField("posláno Zulipem", default=False)

    class Meta:
        verbose_name = "příjemce zprávy osoba"
        verbose_name_plural = "příjemci zpráv osoby"


class MessageTeamRecipient(models.Model):
    message = models.ForeignKey(
        Message, on_delete=models.PROTECT, verbose_name="zpráva"
    )
    team = models.ForeignKey(
        "organization.Team", on_delete=models.CASCADE, verbose_name="tým"
    )
    sent_by_zulip = models.BooleanField("posláno Zulipem", default=False)

    class Meta:
        verbose_name = "příjemce zprávy tým"
        verbose_name_plural = "příjemci zpráv týmy"
