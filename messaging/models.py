from django.contrib import admin
from django.db import models
from django.db.models import Q, Subquery
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from markdown import markdown

from octopus.models import UserAsRoleMixin
from people.models import Person


class Message(UserAsRoleMixin):
    """
    Hromadné zprávy pro osoby
    """

    # meta
    created_at = models.DateTimeField("vytvořena", auto_now_add=True)
    sent_at = models.DateTimeField("odeslána", null=True, blank=True)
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
    # TODO
    # recipients = models.ManyToManyField(
    #     "people.Person", verbose_name="všichni příjemci", blank=True
    # )

    class Meta:
        verbose_name = "zpráva"
        verbose_name_plural = "zprávy"
        ordering = ("-created_at",)

    def __str__(self):
        return self.subject

    @property
    def is_sent(self):
        return self.sent_at is not None

    def get_recipients(self):
        # TODO
        # if self.is_sent:
        #     return self.recipients.all()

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

    def send(self):
        if self.is_sent:
            return

        # TODO
        # self.recipients.set(self.get_recipients())

        self.sent_at = now()
        self.save()

        if self.by_email:
            # TODO
            pass

        if self.by_zulip:
            # TODO
            pass

        if self.by_team_zulip:
            # TODO
            pass

    def body_html(self):
        return markdown(self.body)

    @property
    def body_with_subject_and_user(self):
        return f"*Předmět:* **{self.subject}**\n*Zpráva od: {self.user.person.display_name}*\n----\n{self.body}\n----\n"

    @admin.display(description="obsah")
    def body_preview(self):
        return mark_safe('<div class="markdown-preview">' + self.body_html() + "</div>")

    @admin.display(description="osoby")
    def recipients_info(self):
        recipients = self.get_recipients()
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
