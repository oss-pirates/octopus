from django.conf import settings
from django.contrib import admin
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.db.models import Q, Subquery
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from markdown import markdown
from simple_history.models import HistoricalRecords
from unidecode import unidecode

from octopus.models import UserAsRoleMixin
from people.models import Person

from .utils import format_sms_costs


class SmsCounter(models.Model):
    """
    Počítadlo SMS
    """

    name = models.CharField("název", max_length=255)
    note = models.TextField("poznámka", null=True, blank=True)
    team = models.ForeignKey(
        "organization.Team",
        verbose_name="tým",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )

    class Meta:
        verbose_name = "počítadlo SMS"
        verbose_name_plural = "počítadla SMS"
        ordering = ("name",)

    def __str__(self):
        return self.name

    @classmethod
    def get_avaliable_counters(cls, user):
        gconfig = user.get_active_group_config()
        if gconfig:
            if gconfig.can_be_limited_by_region:
                regions = gconfig.get_user_regions(user)
                if regions:
                    return cls.objects.filter(team__in=regions)
            else:
                return cls.objects.all()
        return cls.objects.none()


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
    region = models.ForeignKey(
        "organization.Team",
        verbose_name="krajské sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    sms_counter = models.ForeignKey(
        SmsCounter,
        verbose_name="počítadlo SMS",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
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
    by_sms_informations = models.BooleanField(
        "informační SMS",
        default=False,
        help_text="přijde členům strany a RegP, kteří mají nastaven příjem informačních SMS",
    )
    by_sms_for_cf = models.BooleanField(
        "mimořádná SMS",
        default=False,
        help_text="přijde členům strany, kteří mají nastaven příjem mimořádných SMS pro CF",
    )
    # content
    subject = models.CharField("předmět", max_length=255)
    body = models.TextField("obsah", null=True, blank=True)
    sms_body = models.TextField("obsah SMS", max_length=160, null=True, blank=True)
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
    # denormalized values saved on send
    email_recipients_count = models.IntegerField("počet příjemců e-mailu", default=0)
    zulip_recipients_count = models.IntegerField("počet příjemců Zulipu", default=0)
    sms_informations_recipients_count = models.IntegerField(
        "počet příjemců informačních SMS", default=0
    )
    sms_for_cf_recipients_count = models.IntegerField(
        "počet příjemců SMS pro CF", default=0
    )
    sms_costs = models.IntegerField("náklady za SMS", default=0)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "zpráva"
        verbose_name_plural = "zprávy"
        ordering = ("-created_at",)
        permissions = [
            ("view_all_messages", "Vidí všechny zprávy"),
            ("send_sms_for_cf", "Může poslat mimořádnou SMS"),
            ("send_sms_informations", "Může poslat informační SMS"),
        ]

    def __str__(self):
        return self.subject

    def save(self, *args, **kwargs):
        if self.sms_body and len(self.sms_body) > 70:
            self.sms_body = unidecode(self.sms_body)

        gconfig = self.user.get_active_group_config()
        if gconfig:
            if gconfig.can_be_limited_by_region:
                regions = gconfig.get_user_regions(self.user)
                if regions:
                    self.region = regions[0]
            else:
                self.region = None

        super().save(*args, **kwargs)

    @property
    def is_sent(self):
        return self.sent_at is not None

    @staticmethod
    def can_send_sms(user):
        return any(
            (
                user.has_perm("messaging.send_sms_informations"),
                user.has_perm("messaging.send_sms_for_cf"),
            )
        )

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

    def get_email_recipients(self, recipients=None):
        if recipients is None:
            recipients = self.get_person_recipients()
        return recipients

    def get_zulip_recipients(self, recipients=None):
        if recipients is None:
            recipients = self.get_person_recipients()
        return recipients.exclude(zulip_id=None)

    def get_sms_for_cf_recipients(self, recipients=None):
        if recipients is None:
            recipients = self.get_person_recipients()
        return recipients.filter(status=Person.Status.MEMBER, sms_for_cf=True).exclude(
            phone=None
        )

    def get_sms_informations_recipients(self, recipients=None):
        if recipients is None:
            recipients = self.get_person_recipients()
        return recipients.filter(
            status__in=[Person.Status.MEMBER, Person.Status.SUPPORTER],
            sms_informations=True,
        ).exclude(phone=None)

    def get_team_zulip_recipients(self):
        return self.teams.exclude(zulip_id=None)

    def has_any_recipient(self):
        recipients = self.get_person_recipients()

        if self.by_email and self.get_email_recipients(recipients).exists():
            return True

        if self.by_zulip and self.get_zulip_recipients(recipients).exists():
            return True

        if self.by_team_zulip and self.get_team_zulip_recipients().exists():
            return True

        if (
            self.by_sms_informations
            and self.get_sms_informations_recipients(recipients).exists()
        ):
            return True

        if self.by_sms_for_cf and self.get_sms_for_cf_recipients(recipients).exists():
            return True

        return False

    def get_sms_costs(self):
        if self.is_sent:
            return self.sms_costs
        if self.by_sms_informations:
            return self.get_sms_informations_recipients_count() * settings.SMS_PRICE
        if self.by_sms_for_cf:
            return self.get_sms_for_cf_recipients_count() * settings.SMS_PRICE
        return 0

    def get_email_recipients_count(self):
        if self.is_sent:
            return self.email_recipients_count
        return self.get_email_recipients().count()

    def get_zulip_recipients_count(self):
        if self.is_sent:
            return self.zulip_recipients_count
        return self.get_zulip_recipients().count()

    def get_sms_informations_recipients_count(self):
        if self.is_sent:
            return self.sms_informations_recipients_count
        return self.get_sms_informations_recipients().count()

    def get_sms_for_cf_recipients_count(self):
        if self.is_sent:
            return self.sms_for_cf_recipients_count
        return self.get_sms_for_cf_recipients().count()

    def send(self):
        from .tasks import send_message  # NOQA circular import

        if self.is_sent:
            return

        if not self.has_any_recipient():
            raise ValueError(f"No recipients for Message ID {self.id}: {self}")

        self.person_recipients.set(self.get_person_recipients())
        self.team_recipients.set(self.teams.all())

        self.email_recipients_count = self.get_email_recipients_count()
        self.zulip_recipients_count = self.get_zulip_recipients_count()
        self.sms_informations_recipients_count = (
            self.get_sms_informations_recipients_count()
        )
        self.sms_for_cf_recipients_count = self.get_sms_for_cf_recipients_count()
        self.sms_costs = self.get_sms_costs()

        self.sent_at = now()
        self.save()

        if settings.SEND_MESSAGES:
            transaction.on_commit(lambda: send_message.delay(self.id))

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

        zulip_count = self.get_zulip_recipients_count()
        zulip_ratio = round(zulip_count / count * 100) if count else 0

        msg_email = f"e-maily: {count}"
        if not self.by_email:
            msg_email = f"<s>{msg_email}</s>"

        msg_zulip = f'přímé zprávy v Zulipu: {zulip_count} <span style="color: #888888">({zulip_ratio} %)</span>'
        if not self.by_zulip:
            msg_zulip = f"<s>{msg_zulip}</s>"

        lines = [msg_email, msg_zulip]

        if self.by_sms_informations:
            sms_count = self.get_sms_informations_recipients_count()
            sms_ratio = round(sms_count / count * 100) if count else 0
            lines.append(
                f'informační SMS: {sms_count} <span style="color: #888888">({sms_ratio} %)</span>'
            )

        if self.by_sms_for_cf:
            sms_count = self.get_sms_for_cf_recipients_count()
            sms_ratio = round(sms_count / count * 100) if count else 0
            lines.append(
                f'mimořádné SMS: {sms_count} <span style="color: #888888">({sms_ratio} %)</span>'
            )

        return mark_safe(f"<p>{'<br>'.join(lines)}</p>")

    @admin.display(description="týmové kanály v Zulipu")
    def recipient_teams_info(self):
        links = set()
        for team in self.get_team_zulip_recipients():
            links.add(team.zulip_id_link())
        value = ", ".join(sorted(links))
        if self.by_team_zulip:
            return mark_safe(value)
        return mark_safe(f"<s>{value}</s>")

    @admin.display(description="SMS")
    def sms_info(self):
        costs = format_sms_costs(self.get_sms_costs())
        if self.is_sent:
            style = ""
        else:
            style = ' style="color: var(--error-fg)"'
        msg = f"náklady <b{style}>{costs} Kč</b> zaplatí <b>{self.sms_counter}</b>"
        if not self.is_sent:
            msg += "<br><span style='color: #D68910'>Jako hospodář potvrzuji, že schvaluji tento výdaj a je pokryt řádně schváleným záměrem.</span>"
        return mark_safe(f"<p>{msg}</p>")


class MessagePersonRecipient(models.Model):
    message = models.ForeignKey(
        Message, on_delete=models.PROTECT, verbose_name="zpráva"
    )
    person = models.ForeignKey(
        "people.Person", on_delete=models.CASCADE, verbose_name="osoba"
    )
    sent_by_email = models.BooleanField("posláno e-mailem", default=False)
    sent_by_zulip = models.BooleanField("posláno Zulipem", default=False)
    sent_by_sms_for_cf = models.BooleanField("posláno mimořádnou SMS", default=False)
    sent_by_sms_informations = models.BooleanField(
        "posláno informační SMS", default=False
    )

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
