import textwrap

from dateutil.parser import parse
from django.conf import settings
from django.contrib import admin
from django.core.mail import EmailMessage
from django.db import models, transaction
from django.db.models import Q, Subquery
from django.template import engines
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from markdown import markdown
from simple_history.models import HistoricalRecords
from unidecode import unidecode

from octopus.models import UserAsRoleMixin
from octopus.utils import format_grey, format_orange, format_red, render_datetime
from people.models import Person
from sync.connections import helios_api, pz_api

from .utils import calc_ratio, format_sms_costs

TEXT_PLANNED_RECIPIENTS = (
    "<br>* <em>"
    + format_grey(
        "Při naplánovaném odeslání se počty příjemců mohou změnit dle aktuální situace v momentě odeslání."
    )
    + "</em>"
)
TEXT_PLANNED_COSTS = (
    "<br>* <em>"
    + format_grey(
        "Při naplánovaném odeslání se náklady mohou změnit dle aktuální situace v momentě odeslání."
    )
    + "</em>"
)
TEXT_COSTS_AGREEMENT = format_orange(
    "Jako hospodář potvrzuji, že schvaluji tento výdaj a je pokryt řádně schváleným záměrem."
)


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


class MessageBase(UserAsRoleMixin):
    """
    Base třída na hromadné zprávy
    """

    # meta
    created_at = models.DateTimeField("vytvořena", auto_now_add=True)
    schedule_send_at = models.DateTimeField("poslat později", null=True, blank=True)
    is_scheduled = models.BooleanField("odeslání naplánováno", default=False)
    sent_at = models.DateTimeField("odeslána", null=True, blank=True)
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
    by_email = models.BooleanField("e-mailem", default=False)
    by_zulip = models.BooleanField("přímou zprávou v Zulipu", default=False)
    # content
    subject = models.CharField("předmět", max_length=255)
    body = models.TextField("obsah", null=True, blank=True)
    sms_body = models.TextField("obsah SMS", max_length=160, null=True, blank=True)
    # denormalized values saved on send
    email_recipients_count = models.IntegerField("počet příjemců e-mailu", default=0)
    zulip_recipients_count = models.IntegerField("počet příjemců Zulipu", default=0)
    sms_costs = models.IntegerField("náklady za SMS", default=0)

    class Meta:
        abstract = True
        ordering = ("-created_at",)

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

    @property
    def body_with_subject_and_user(self):
        return f"*Předmět:* **{self.subject}**\n*Zpráva od: {self.user.person.display_name}*\n----\n{self.body}\n----\n"

    def body_html(self):
        content = markdown(self.body, extensions=["nl2br", "sane_lists", "tables"])
        content = content.replace(
            "<table>", '<table cellpadding="3" cellspacing="0" border="1">'
        )
        return content

    def from_email(self):
        raise NotImplementedError

    def reply_to_emails(self):
        raise NotImplementedError

    def make_email_message(self, person, subject_postfix=None):
        if subject_postfix:
            subject = f"{self.subject} {subject_postfix}"
        else:
            subject = self.subject

        email = EmailMessage(
            subject=subject,
            body=self.body_html(),
            from_email=self.from_email(),
            to=[person.first_available_email],
            reply_to=self.reply_to_emails(),
        )
        email.content_subtype = "html"
        return email

    @admin.display(description="obsah")
    def body_preview(self):
        return mark_safe('<div class="markdown-preview">' + self.body_html() + "</div>")

    def get_email_recipients_count(self):
        if self.is_sent:
            return self.email_recipients_count
        return self.get_email_recipients().count()

    def get_zulip_recipients_count(self):
        if self.is_sent:
            return self.zulip_recipients_count
        return self.get_zulip_recipients().count()


class Message(MessageBase):
    """
    Běžné hromadné zprávy pro osoby
    """

    # meta
    is_private = models.BooleanField(
        "důvěrná",
        default=False,
        help_text="v Chobotnici ji vidí jen autor (a KK, AO a TO)",
    )
    user_as_email_sender = models.BooleanField(
        "E-mail poslat mým jménem", default=False
    )
    # channels
    by_team_zulip = models.BooleanField("týmovým kanálem v Zulipu", default=False)
    by_sms_info = models.BooleanField("informační SMS", default=False)
    by_sms_for_cf = models.BooleanField("mimořádná SMS", default=False)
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
    # final targets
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
    sms_info_recipients_count = models.IntegerField(
        "počet příjemců informačních SMS", default=0
    )
    sms_for_cf_recipients_count = models.IntegerField(
        "počet příjemců SMS pro CF", default=0
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "zpráva"
        verbose_name_plural = "zprávy"
        permissions = [
            ("view_all_messages", "Vidí všechny zprávy"),
            ("send_sms_for_cf", "Může poslat mimořádnou SMS"),
            ("send_sms_info", "Může poslat informační SMS"),
        ]

    def from_email(self):
        if self.user_as_email_sender:
            return f"{self.user.person.display_name} <{settings.MESSAGES_FROM_EMAIL}>"
        return f"{settings.MESSAGES_FROM_NAME} <{settings.MESSAGES_FROM_EMAIL}>"

    def reply_to_emails(self):
        return [self.user.person.pirate_email or self.user.person.first_available_email]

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

        return Person.objects.filter(condition).distinct()

    def get_email_recipients(self):
        return self.get_person_recipients()

    def get_zulip_recipients(self):
        return self.get_person_recipients().exclude(zulip_id=None)

    def get_sms_for_cf_recipients(self):
        return (
            self.get_person_recipients()
            .filter(status=Person.Status.MEMBER, sms_for_cf=True)
            .exclude(phone=None)
        )

    def get_sms_info_recipients(self):
        return (
            self.get_person_recipients()
            .filter(
                status__in=[Person.Status.MEMBER, Person.Status.SUPPORTER],
                sms_info=True,
            )
            .exclude(phone=None)
        )

    def get_team_zulip_recipients(self):
        return self.teams.exclude(zulip_id=None)

    def has_any_recipient(self):
        if self.by_email and self.get_email_recipients().exists():
            return True
        if self.by_zulip and self.get_zulip_recipients().exists():
            return True
        if self.by_team_zulip and self.get_team_zulip_recipients().exists():
            return True
        if self.by_sms_info and self.get_sms_info_recipients().exists():
            return True
        if self.by_sms_for_cf and self.get_sms_for_cf_recipients().exists():
            return True
        return False

    def get_sms_costs(self):
        if self.is_sent:
            return self.sms_costs
        if self.by_sms_info:
            return self.get_sms_info_recipients_count() * settings.SMS_PRICE
        if self.by_sms_for_cf:
            return self.get_sms_for_cf_recipients_count() * settings.SMS_PRICE
        return 0

    def get_sms_info_recipients_count(self):
        if self.is_sent:
            return self.sms_info_recipients_count
        return self.get_sms_info_recipients().count()

    def get_sms_for_cf_recipients_count(self):
        if self.is_sent:
            return self.sms_for_cf_recipients_count
        return self.get_sms_for_cf_recipients().count()

    def schedule_send_or_send_now(self):
        if self.is_sent or self.is_scheduled:
            return

        if self.schedule_send_at is not None:
            self.is_scheduled = True
            self.save()
        else:
            self.send()

    def send(self):
        from .tasks import send_message  # NOQA circular import

        if self.is_sent:
            return

        self.person_recipients.set(self.get_person_recipients())
        self.team_recipients.set(self.teams.all())

        self.email_recipients_count = self.get_email_recipients_count()
        self.zulip_recipients_count = self.get_zulip_recipients_count()
        self.sms_info_recipients_count = self.get_sms_info_recipients_count()
        self.sms_for_cf_recipients_count = self.get_sms_for_cf_recipients_count()
        self.sms_costs = self.get_sms_costs()

        self.sent_at = now()
        self.save()

        if settings.SEND_MESSAGES:
            transaction.on_commit(lambda: send_message.delay(self.id))

    @admin.display(description="osoby")
    def recipients_info(self):
        lines = []
        count = self.get_person_recipients().count()

        email_count = self.get_email_recipients_count()
        email_ratio = calc_ratio(email_count, count)

        msg_email = f"e-maily: {email_count} " + format_grey(f"({email_ratio}%)")
        if not self.by_email:
            msg_email = f"<s>{msg_email}</s>"
        lines.append(msg_email)

        zulip_count = self.get_zulip_recipients_count()
        zulip_ratio = calc_ratio(zulip_count, count)

        msg_zulip = f"přímé zprávy v Zulipu: {zulip_count} " + format_grey(
            f"({zulip_ratio}%)"
        )
        if not self.by_zulip:
            msg_zulip = f"<s>{msg_zulip}</s>"
        lines.append(msg_zulip)

        if self.by_sms_info:
            sms_count = self.get_sms_info_recipients_count()
            sms_ratio = calc_ratio(sms_count, count)
            lines.append(
                f"informační SMS: {sms_count} " + format_grey(f"({sms_ratio}%)")
            )

        if self.by_sms_for_cf:
            sms_count = self.get_sms_for_cf_recipients_count()
            sms_ratio = calc_ratio(sms_count, count)
            lines.append(
                f"mimořádné SMS: {sms_count} " + format_grey(f"({sms_ratio}%)")
            )

        if self.schedule_send_at:
            lines.append(TEXT_PLANNED_RECIPIENTS)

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
        lines = []

        costs = f"{format_sms_costs(self.get_sms_costs())} Kč"
        if not self.is_sent:
            costs = format_red(costs)
        lines.append(f"náklady <b>{costs}</b> zaplatí <b>{self.sms_counter}</b>")

        if not self.is_sent:
            lines.append(TEXT_COSTS_AGREEMENT)

        if self.schedule_send_at:
            lines.append(TEXT_PLANNED_COSTS)

        return mark_safe(f"<p>{'<br>'.join(lines)}</p>")

    @admin.display(description="odeslána")
    def send_info(self):
        if self.is_sent:
            return render_datetime(self.sent_at)
        if self.is_scheduled:
            return format_grey(f"{render_datetime(self.schedule_send_at)} *")
        return "-"


class VotingMessage(MessageBase):
    """
    Hromadné zprávy o hlasování
    """

    class TargetVoters(models.TextChoices):
        NOT_VOTED = "not_voted", "nehlasovali"
        VOTED = "voted", "hlasovali"
        ALL = "all", "všichni"

    # meta
    election_uuid = models.CharField("UUID hlasování", max_length=50)
    sms_schedule_send_at = models.DateTimeField(
        "SMS poslat později", null=True, blank=True
    )
    is_sms_scheduled = models.BooleanField("odeslání SMS naplánováno", default=False)
    sms_sent_at = models.DateTimeField("SMS odeslány", null=True, blank=True)
    # channels
    by_sms_voting = models.BooleanField("hlasovací SMS", default=False)
    # targets
    target_voters = models.CharField(
        "cíloví voliči",
        max_length=10,
        choices=TargetVoters.choices,
        default=TargetVoters.ALL,
    )
    target_voters_sms = models.CharField(
        "cíloví voliči SMS",
        max_length=10,
        choices=TargetVoters.choices,
        default=TargetVoters.NOT_VOTED,
    )
    # final targets
    person_recipients = models.ManyToManyField(
        "people.Person",
        verbose_name="příjemci osoby",
        blank=True,
        through="VotingMessageRecipient",
    )
    # denormalized values saved on send
    sms_voting_recipients_count = models.IntegerField(
        "počet příjemců hlasovacích SMS", default=0
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "hlasovací zpráva"
        verbose_name_plural = "hlasovací zprávy"
        permissions = [
            ("send_sms_voting", "Může poslat hlasovací SMS"),
        ]

    @property
    def is_sms_sent(self):
        return self.sms_sent_at is not None

    def from_email(self):
        return f"{settings.VOTING_FROM_NAME} <{settings.VOTING_FROM_EMAIL}>"

    def reply_to_emails(self):
        return [
            self.user.person.pirate_email or self.user.person.first_available_email,
            settings.VOTING_FROM_EMAIL,
        ]

    def get_election(self):
        if not hasattr(self, "_election_data"):
            self._election_data = helios_api.get_election(self.election_uuid)
        return self._election_data

    def get_voters_all(self):
        usernames = [
            v["username"].lower() for v in self.get_election().get("voters", [])
        ]
        return Person.objects.filter(username_clean__in=usernames)

    def get_voters_voted(self):
        usernames = [
            v["username"].lower()
            for v in self.get_election().get("voters", [])
            if v["has_voted"]
        ]
        return Person.objects.filter(username_clean__in=usernames)

    def get_voters_not_voted(self):
        usernames = [
            v["username"].lower()
            for v in self.get_election().get("voters", [])
            if not v["has_voted"]
        ]
        return Person.objects.filter(username_clean__in=usernames)

    def get_person_recipients(self):
        if self.is_sent:
            return self.person_recipients.all()
        return self.get_voters_all()

    def get_email_recipients(self):
        if self.target_voters == VotingMessage.TargetVoters.VOTED:
            return self.get_voters_voted()
        if self.target_voters == VotingMessage.TargetVoters.NOT_VOTED:
            return self.get_voters_not_voted()
        return self.get_voters_all()

    def get_zulip_recipients(self):
        if self.target_voters == VotingMessage.TargetVoters.VOTED:
            recipients = self.get_voters_voted()
        elif self.target_voters == VotingMessage.TargetVoters.NOT_VOTED:
            recipients = self.get_voters_not_voted()
        else:
            recipients = self.get_voters_all()
        return recipients.exclude(zulip_id=None)

    def get_sms_voting_recipients(self):
        if self.target_voters_sms == VotingMessage.TargetVoters.VOTED:
            recipients = self.get_voters_voted()
        elif self.target_voters_sms == VotingMessage.TargetVoters.NOT_VOTED:
            recipients = self.get_voters_not_voted()
        else:
            recipients = self.get_voters_all()

        return recipients.filter(
            status__in=[Person.Status.MEMBER, Person.Status.SUPPORTER],
            sms_voting=True,
        ).exclude(phone=None)

    def has_any_recipient(self):
        if self.by_email and self.get_email_recipients().exists():
            return True
        if self.by_zulip and self.get_zulip_recipients().exists():
            return True
        if self.by_sms_voting and self.get_sms_voting_recipients().exists():
            return True
        return False

    def get_sms_costs(self):
        if self.is_sms_sent:
            return self.sms_costs
        if self.by_sms_voting:
            return self.get_sms_voting_recipients_count() * settings.SMS_PRICE
        return 0

    def get_sms_voting_recipients_count(self):
        if self.is_sms_sent:
            return self.sms_voting_recipients_count
        return self.get_sms_voting_recipients().count()

    def schedule_send_or_send_now(self):
        do_save = False
        call_send = False
        call_send_sms = False

        if self.schedule_send_at and not self.sms_schedule_send_at:
            self.sms_schedule_send_at = self.schedule_send_at
            do_save = True

        if not self.is_sent:
            if not self.is_scheduled:
                if self.schedule_send_at is not None:
                    self.is_scheduled = True
                    do_save = True
                else:
                    call_send = True

        if not self.is_sms_sent:
            if not self.is_sms_scheduled:
                if self.sms_schedule_send_at is not None:
                    self.is_sms_scheduled = True
                    do_save = True
                else:
                    call_send_sms = True

        dt_now = now()

        if call_send:
            self.send(dt_now=dt_now, skip_save=True)

        if call_send_sms:
            self.send_sms(dt_now=dt_now, skip_save=True)

        if do_save or call_send or call_send_sms:
            self.save()

    def send(self, *, dt_now=None, skip_save=False):
        from .tasks import send_voting_message  # NOQA circular import

        if self.is_sent:
            return

        self.person_recipients.set(self.get_person_recipients())

        self.email_recipients_count = self.get_email_recipients_count()
        self.zulip_recipients_count = self.get_zulip_recipients_count()

        self.sent_at = dt_now or now()
        if not skip_save:
            self.save()

        if settings.SEND_MESSAGES:
            transaction.on_commit(lambda: send_voting_message.delay(self.id))

    def send_sms(self, *, dt_now=None, skip_save=False):
        from .tasks import send_voting_message_sms  # NOQA circular import

        if self.is_sms_sent:
            return

        self.sms_voting_recipients_count = self.get_sms_voting_recipients_count()
        self.sms_costs = self.get_sms_costs()

        self.sms_sent_at = dt_now or now()
        if not skip_save:
            self.save()

        if settings.SEND_MESSAGES:
            transaction.on_commit(lambda: send_voting_message_sms.delay(self.id))

    @admin.display(description="osoby")
    def recipients_info(self):
        lines = []

        voters_count = len(self.get_voters_all())
        voters_voted_count = len(self.get_voters_voted())
        voters_not_voted_count = len(self.get_voters_not_voted())

        if self.target_voters == VotingMessage.TargetVoters.VOTED:
            target_voters_count = voters_voted_count
        elif self.target_voters == VotingMessage.TargetVoters.NOT_VOTED:
            target_voters_count = voters_not_voted_count
        else:
            target_voters_count = voters_count

        if self.target_voters_sms == VotingMessage.TargetVoters.VOTED:
            target_voters_sms_count = voters_voted_count
        elif self.target_voters_sms == VotingMessage.TargetVoters.NOT_VOTED:
            target_voters_sms_count = voters_not_voted_count
        else:
            target_voters_sms_count = voters_count

        voters_msg = f"voličů: {voters_count} ; hlasovalo: {voters_voted_count} ; nehlasovalo: {voters_not_voted_count}"
        lines.append(voters_msg)

        email_count = self.get_email_recipients_count()
        email_ratio = calc_ratio(email_count, target_voters_count)

        msg_email = f"e-maily: {email_count} " + format_grey(
            f"({email_ratio}% z {target_voters_count})"
        )
        if not self.by_email:
            msg_email = f"<s>{msg_email}</s>"
        lines.append(msg_email)

        zulip_count = self.get_zulip_recipients_count()
        zulip_ratio = calc_ratio(zulip_count, target_voters_count)

        msg_zulip = f"přímé zprávy v Zulipu: {zulip_count} " + format_grey(
            f"({zulip_ratio}% z {target_voters_count})"
        )
        if not self.by_zulip:
            msg_zulip = f"<s>{msg_zulip}</s>"
        lines.append(msg_zulip)

        sms_count = self.get_sms_voting_recipients_count()
        sms_ratio = calc_ratio(sms_count, target_voters_sms_count)

        msg_sms = f"hlasovací SMS: {sms_count} " + format_grey(
            f"({sms_ratio}% z {target_voters_sms_count})"
        )
        if not self.by_sms_voting:
            msg_sms = f"<s>{msg_sms}</s>"
        lines.append(msg_sms)

        if self.schedule_send_at or self.sms_schedule_send_at:
            lines.append(TEXT_PLANNED_RECIPIENTS)

        return mark_safe(f"<p>{'<br>'.join(lines)}</p>")

    @admin.display(description="SMS")
    def sms_info(self):
        lines = []

        costs = f"{format_sms_costs(self.get_sms_costs())} Kč"
        if not self.is_sent:
            costs = format_red(costs)
        lines.append(f"náklady <b>{costs}</b> zaplatí <b>{self.sms_counter}</b>")

        if not self.is_sent:
            lines.append(TEXT_COSTS_AGREEMENT)

        if self.schedule_send_at or self.sms_schedule_send_at:
            lines.append(TEXT_PLANNED_COSTS)

        return mark_safe(f"<p>{'<br>'.join(lines)}</p>")

    @admin.display(description="hlasování")
    def election_link(self, name=None):
        if not name:
            name = self.get_election().get("name", "neexistuje")
        return format_html(
            '<a href="{}" target="_blank">{}</a>',
            self.get_election().get("url", "#"),
            name,
        )

    @admin.display(description="hlasování")
    def election_link_short(self):
        name = textwrap.shorten(
            self.get_election().get("name", "neexistuje"), width=50, placeholder=" ..."
        )
        return self.election_link(name)

    @admin.display(description="odeslána")
    def send_info(self):
        if self.by_email or self.by_zulip:
            if self.is_sent:
                return render_datetime(self.sent_at)
            if self.is_scheduled:
                return format_grey(f"{render_datetime(self.schedule_send_at)} *")
        return "-"

    @admin.display(description="SMS odeslány")
    def sms_send_info(self):
        if self.by_sms_voting:
            if self.is_sms_sent:
                return render_datetime(self.sms_sent_at)
            if self.is_sms_scheduled:
                return format_grey(f"{render_datetime(self.sms_schedule_send_at)} *")
        return "-"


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
    sent_by_sms_info = models.BooleanField("posláno informační SMS", default=False)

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


class VotingMessageRecipient(models.Model):
    voting_message = models.ForeignKey(
        VotingMessage, on_delete=models.PROTECT, verbose_name="zpráva"
    )
    person = models.ForeignKey(
        "people.Person", on_delete=models.CASCADE, verbose_name="osoba"
    )
    sent_by_email = models.BooleanField("posláno e-mailem", default=False)
    sent_by_zulip = models.BooleanField("posláno Zulipem", default=False)
    sent_by_sms_voting = models.BooleanField("posláno hlasovací SMS", default=False)

    class Meta:
        verbose_name = "příjemce hlasovací zprávy"
        verbose_name_plural = "příjemci hlasovacích zpráv"


class MessageTemplate(UserAsRoleMixin):
    """
    Třída pro šablony zpráv
    """

    class Type(models.TextChoices):
        COMMON = "common", "zpráva"
        VOTING = "voting", "hlasovací zpráva"

    type = models.CharField(
        "typ", max_length=10, choices=Type.choices, default=Type.COMMON, db_index=True
    )
    name = models.CharField("název šablony", max_length=255)
    is_public = models.BooleanField("viditelná pro všechny", default=False)
    is_shared = models.BooleanField("všichni můžou upravovat", default=False)
    # content
    subject = models.CharField("předmět", null=True, blank=True, max_length=255)
    body = models.TextField("obsah", null=True, blank=True)
    sms_body = models.TextField("obsah SMS", max_length=160, null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "šablona zprávy"
        verbose_name_plural = "šablony zpráv"
        ordering = ("-type", "name")
        permissions = [
            ("edit_voting_message_templates", "Editovat šablony hlasovacích zpráv"),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.sms_body and len(self.sms_body) > 70:
            self.sms_body = unidecode(self.sms_body)

        if self.is_shared:
            self.is_public = True

        if self.type == MessageTemplate.Type.VOTING:
            self.is_shared = False
            self.is_public = False

        # remove ToastUiWidget escaping
        if self.body:
            self.body = self.body.replace("{{ election\_", "{{ election_")
        if self.sms_body:
            self.sms_body = self.sms_body.replace("{{ election\_", "{{ election_")

        super().save(*args, **kwargs)

    @staticmethod
    def get_election_context(election):
        start_dt = election.get("voting_start_at")
        if start_dt:
            start_dt = render_datetime(parse(start_dt), "SHORT_DATETIME_FORMAT")

        end_dt = election.get("voting_end_at")
        if end_dt:
            end_dt = render_datetime(parse(end_dt), "SHORT_DATETIME_FORMAT")

        context = {
            "election_name": election["name"],
            "election_url": election["url"],
            "election_start": start_dt,
            "election_end": end_dt,
        }
        return context

    def render_subject(self, election):
        django_engine = engines["django"]
        template = django_engine.from_string(self.subject)
        return template.render(self.get_election_context(election))

    def render_body(self, election, user):
        django_engine = engines["django"]
        template = django_engine.from_string(self.body)
        context = self.get_election_context(election)
        if "{{ election_url }}" in self.body:
            response = pz_api.create_shortcut(
                user.sso_id,
                election["url"],
                title=f"Hlasovací zpráva: {election['name']}",
            )
            context["election_url"] = response["short_url"]
        return template.render(context)

    def render_sms_body(self, election, user):
        django_engine = engines["django"]
        template = django_engine.from_string(self.sms_body)
        context = self.get_election_context(election)
        if "{{ election_url }}" in self.sms_body:
            response = pz_api.create_shortcut(
                user.sso_id,
                election["url"],
                title=f"Hlasovací SMS: {election['name']}",
            )
            context["election_url"] = response["short_url"]
        return template.render(context)
