import secrets
from functools import cached_property

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import admin
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.lookups import Unaccent
from django.core.mail import EmailMessage
from django.db import models
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.db.models.signals import m2m_changed
from django.urls import reverse
from django.utils.html import format_html
from django.utils.timezone import now
from django_jsonform.models.fields import JSONField
from taggit.managers import TaggableManager
from taggit.models import ItemBase, TagBase

from notifications.models import EmailTemplate
from notifications.process import send_person_event_notifications
from octopus.utils import Color, bool_icon_alt
from organization.automation import process_team_membership
from shared.utils import make_smtp_password

from .managers import PersonQuerySet
from .utils import ProxyAwareHistoricalRecords, make_name

NOTE_SUPPORTER_BEGIN = "Splněny podmínky RegP (ověření a přijetí)."
NOTE_SUPPORTER_END_UNVERIFIED = (
    "Zrušen status RegP na základě storna ověření totožnosti."
)
NOTE_MEMBERSHIP_BEGIN = "Splněny podmínky členství (přijetí, přihláška a platba)."
NOTE_MEMBERSHIP_EXPULSED = "Na základě vyloučení člena."
NOTE_SUSPENSION_PAYMENT_END = "Obnova členství po zaplacení příspěvku."


class SystemTag(TagBase):
    class Meta:
        verbose_name = "Systémový tag"
        verbose_name_plural = "Systémové tagy"


class ProblemTag(TagBase):
    class Meta:
        verbose_name = "Problémový tag"
        verbose_name_plural = "Problémové tagy"


class PersonSystemTags(ItemBase):
    tag = models.ForeignKey(
        SystemTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class PersonProblemTags(ItemBase):
    tag = models.ForeignKey(
        ProblemTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class Person(models.Model):
    """
    Model reprezentující (meta)fyzickou osobu.

    Koukni na pomocné objects Manager metody v managers.PersonQuerySet

    Změny tagů se logují pomocí signálu m2m_changed, viz `log_tags_changes`.
    """

    class Status(models.TextChoices):
        PERSON = "person", "osoba"
        MEMBER = "member", "člen"
        SUSPENDED_MEMBER = "suspended_member", "PozČ"
        SUPPORTER = "supporter", "RegP"
        SUSPENDED_SUPPORTER = "suspended_supporter", "PozRegP"
        DEAD = "dead", "nežije"

    STATUS_COLORS = {
        Status.PERSON: Color.DARK_GREY,
        Status.SUPPORTER: Color.BLUE,
        Status.MEMBER: Color.GREEN,
        Status.SUSPENDED_MEMBER: Color.ORANGE,
        Status.SUSPENDED_SUPPORTER: Color.PURPLE,
        Status.DEAD: Color.GREY,
    }

    STATUS_MARKS = {
        Status.PERSON: "○",
        Status.SUPPORTER: "●",
        Status.MEMBER: "●",
        Status.SUSPENDED_MEMBER: "●",
        Status.SUSPENDED_SUPPORTER: "●",
        Status.DEAD: "✝",
    }

    class Application(models.TextChoices):
        NO = "no", "ne"
        YES = "yes", "ano"
        SCAN = "scan", "scan"

    class Sex(models.TextChoices):
        MALE = "M", "muž"
        FEMALE = "F", "žena"
        __empty__ = "neuvedeno"

    class Gender(models.TextChoices):
        MALE = "M", "muž"
        FEMALE = "F", "žena"
        NONBINARY = "X", "nebinární"
        __empty__ = "neuveden"

    class Visibility(models.IntegerChoices):
        SHOW_TO_ADMINISTRATION = 10, "administrativa"
        SHOW_TO_MEMBERS = 20, "administrativa a členové"
        SHOW_TO_SUPPORTERS = 30, "administrativa, členové a registrovaní příznivci"
        SHOW_TO_LOGGED_IN = 40, "kdokoliv přihlášený"
        SHOW_TO_ANYONE = 50, "kdokoliv"

    # status

    status = models.CharField(
        "status",
        max_length=30,
        choices=Status.choices,
        default=Status.PERSON,
        db_index=True,
    )
    is_verified = models.BooleanField("totožnost ověřena", default=False)
    is_membership_banned = models.BooleanField("zákaz žádat o členství", default=False)
    is_supporter_banned = models.BooleanField("zákaz žádat o RegP", default=False)
    note = models.TextField(
        "poznámka",
        null=True,
        blank=True,
        help_text="Poznámka je společná a vidí ji všichni kdo mají přístup do detailu osoby.",
    )
    has_nda = models.BooleanField("má podepsanou NDA", default=False)
    can_be_contacted = models.BooleanField("možno kontaktovat", default=True)
    sms_notifications = models.BooleanField("SMS upozornění na hlasování", default=True)
    sms_informations = models.BooleanField(
        "dostávat mimořádné informační SMS", default=False
    )

    # osobní údaje

    official_first_name = models.CharField(
        "úřední jména", max_length=255, null=True, blank=True
    )
    official_last_name = models.CharField(
        "úřední příjmení", max_length=255, null=True, blank=True
    )
    display_first_name = models.CharField(
        "zobrazovaná jména", max_length=255, null=True, blank=True
    )
    display_last_name = models.CharField(
        "zobrazovaná příjmení", max_length=255, null=True, blank=True
    )
    is_display_name_approved = models.BooleanField(
        "zobrazované jméno schváleno", default=False
    )
    degree_before_name = models.CharField(
        "tituly před jménem", max_length=255, null=True, blank=True
    )
    degree_after_name = models.CharField(
        "tituly za jménem", max_length=255, null=True, blank=True
    )
    birth_date = models.DateField("datum narození", null=True, blank=True)
    official_sex = models.CharField(
        "úřední pohlaví", max_length=1, choices=Sex.choices, null=True, blank=True
    )
    gender = models.CharField(
        "gender", max_length=1, choices=Gender.choices, null=True, blank=True
    )
    citizenship = models.CharField("občanství", max_length=255, null=True, blank=True)
    occupation = models.CharField("povolání", max_length=255, null=True, blank=True)

    # kontaktní údaje

    registration_email = models.EmailField("registrační email", unique=True)
    # lowercase kopie kvůli unikátnosti
    registration_email_clean = models.EmailField(
        "čistý registrační email", unique=True, null=True, blank=True
    )
    contact_email = models.EmailField("kontaktní email", null=True, blank=True)
    contact_email_visibility = models.IntegerField(
        "viditelnost kontaktního emailu",
        choices=Visibility.choices,
        default=Visibility.SHOW_TO_ADMINISTRATION,
    )
    phone = models.CharField("telefon", max_length=255, null=True, blank=True)
    phone_visibility = models.IntegerField(
        "viditelnost telefonu",
        choices=Visibility.choices,
        default=Visibility.SHOW_TO_ADMINISTRATION,
    )
    databox_id = models.CharField(
        "ID datové schránky", max_length=255, null=True, blank=True
    )
    databox_id_visibility = models.IntegerField(
        "viditelnost ID datové schránky",
        choices=Visibility.choices,
        default=Visibility.SHOW_TO_ADMINISTRATION,
    )
    permanent_address_name = models.CharField(
        "trvalá adresa jméno", max_length=255, null=True, blank=True
    )
    permanent_address_street = models.CharField(
        "trvalá adresa ulice a číslo popisné/orientační",
        max_length=255,
        null=True,
        blank=True,
    )
    permanent_address_city = models.CharField(
        "trvalá adresa obec", max_length=255, null=True, blank=True
    )
    permanent_address_zip = models.CharField(
        "trvalá adresa PSČ", max_length=255, null=True, blank=True
    )
    contact_address_name = models.CharField(
        "kontaktní adresa jméno", max_length=255, null=True, blank=True
    )
    contact_address_street = models.CharField(
        "kontaktní adresa ulice a číslo popisné/orientační",
        max_length=255,
        null=True,
        blank=True,
    )
    contact_address_city = models.CharField(
        "kontaktní adresa obec", max_length=255, null=True, blank=True
    )
    contact_address_zip = models.CharField(
        "kontaktní adresa PSČ", max_length=255, null=True, blank=True
    )
    contact_address_visibility = models.IntegerField(
        "viditelnost kontaktní adresy",
        choices=Visibility.choices,
        default=Visibility.SHOW_TO_ADMINISTRATION,
    )
    contact_address_is_same = models.BooleanField(
        "kontaktní adresa je stejná jako trvalá", default=False
    )

    # systémové údaje

    username = models.CharField(
        "uživatelské jméno", max_length=255, unique=True, null=True, blank=True
    )
    # lowercase kopie kvůli unikátnosti
    username_clean = models.CharField(
        "čisté uživatelské jméno", max_length=255, unique=True, null=True, blank=True
    )
    forum_id = models.IntegerField("ID ve fóru", unique=True, null=True, blank=True)
    people_db_id = models.IntegerField(
        "ID v databázi People", unique=True, null=True, blank=True
    )
    keycloak_id = models.CharField(
        "Keycloak ID", max_length=40, unique=True, null=True, blank=True
    )
    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )
    zulip_id = models.IntegerField("Zulip ID", unique=True, null=True, blank=True)
    can_use_smtp = models.BooleanField("SMTP povoleno", default=False)
    smtp_password = models.CharField(
        "SMTP heslo", max_length=255, null=True, blank=True
    )

    # info týkající členství

    last_payment = models.DateField("datum platby", null=True, blank=True)
    next_payment = models.DateField("příští platba", null=True, blank=True)

    applying_first_time = models.CharField(
        "Ucházíte se o členství u Pirátů poprvé?", max_length=255, null=True, blank=True
    )
    past_political_membership = models.CharField(
        "Jste nebo byl/a jste v minulosti členem jiné politické strany či hnutí? Pokud ano, kdy a jaké?",
        max_length=255,
        null=True,
        blank=True,
    )
    criminal_record = models.CharField(
        (
            "Odsoudil Vás v minulosti soud pravomocně za úmyslný trestný čin, či je proti"
            " Vám v současnosti vedeno trestní stíhání? Pokud ano, z jakého důvodu?"
        ),
        max_length=255,
        null=True,
        blank=True,
    )

    # oblastní sdružení ke kterému osoba nejblíže náleží (MS či KS)
    home_team = models.ForeignKey(
        "organization.Team",
        verbose_name="domácí sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    # denormalizované KS a MS z home_team pro efektivní filtrování
    region = models.ForeignKey(
        "organization.Team",
        verbose_name="krajské sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    district = models.ForeignKey(
        "organization.Team",
        verbose_name="místní sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    # oblastní sdružení kde osoba hostuje
    guest_team = models.ForeignKey(
        "organization.Team",
        verbose_name="hostující sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    # ostatní

    system_tags = TaggableManager(
        "systémové tagy", through=PersonSystemTags, blank=True
    )
    problem_tags = TaggableManager(
        "administrativní problémy", through=PersonProblemTags, blank=True
    )

    history = ProxyAwareHistoricalRecords(
        inherit=True, table_name="people_historicalperson"
    )

    objects = PersonQuerySet.as_manager()

    class Meta:
        verbose_name = "osoba"
        verbose_name_plural = "lidé"
        ordering = (
            Unaccent(Coalesce("display_last_name", "official_last_name")),
            Unaccent(Coalesce("display_first_name", "official_first_name")),
            "id",
        )
        permissions = [("approve_display_name", "Může schválit zobrazované jméno")]

    def __str__(self):
        identifier = self.username or self.registration_email
        return f"{self.display_name} ({identifier})"

    def save(self, *args, **kwargs):
        self.registration_email_clean = (
            self.registration_email.lower() if self.registration_email else None
        )
        self.username_clean = self.username.lower() if self.username else None

        for ending in settings.BANNED_REGISTRATION_EMAILS:
            if self.registration_email_clean.endswith(ending):
                raise ValueError(f"Email @{ending} nelze použít jako registrační.")

        if self.home_team:
            if self.home_team.type == self.home_team.Type.MS:
                self.region = self.home_team.region
                self.district = self.home_team
            elif self.home_team.type == self.home_team.Type.KS:
                self.region = self.home_team
                self.district = None
            else:
                raise ValueError("Wrong type of home_team.")
        else:
            self.region = None
            self.district = None

        if self.guest_team:
            if self.guest_team == self.home_team or self.guest_team == self.region:
                raise ValueError("Wrong guest team.")
            if self.guest_team.type not in [
                self.guest_team.Type.KS,
                self.guest_team.Type.MS,
            ]:
                raise ValueError("Wrong type of guest team.")

        if self.contact_address_is_same:
            self.contact_address_name = self.permanent_address_name
            self.contact_address_street = self.permanent_address_street
            self.contact_address_city = self.permanent_address_city
            self.contact_address_zip = self.permanent_address_zip
        elif (
            self.contact_address_name == self.permanent_address_name
            and self.contact_address_street == self.permanent_address_street
            and self.contact_address_city == self.permanent_address_city
            and self.contact_address_zip == self.permanent_address_zip
        ):
            self.contact_address_is_same = True

        if (
            self.display_first_name == self.official_first_name
            and self.display_last_name == self.official_last_name
        ):
            self.display_first_name = None
            self.display_last_name = None

        if not self.display_first_name and not self.display_last_name:
            self.is_display_name_approved = False

        super().save(*args, **kwargs)

        self._update_related_candidates()
        self._update_related_agents()
        self._update_related_user()

    def save_without_historical_record(self, *args, **kwargs):
        self.skip_history_when_saving = True
        try:
            self.save(*args, **kwargs)
        finally:
            del self.skip_history_when_saving

    def _update_related_user(self):
        user = self.get_user()
        if user:
            if self.is_display_name_approved:
                first_name = self.display_first_name or self.official_first_name
                last_name = self.display_last_name or self.official_last_name
            else:
                first_name = self.official_first_name
                last_name = self.official_last_name

            changed = False
            if first_name and user.first_name != first_name:
                user.first_name = first_name
                changed = True
            if last_name and user.last_name != last_name:
                user.last_name = last_name
                changed = True
            if changed:
                user.save()

    def _update_related_candidates(self):
        for candidate in self.candidate_set.filter(candidates_list__is_frozen=False):
            candidate.save()

    def _update_related_agents(self):
        for candidates_list in self.agents.filter(is_frozen=False):
            candidates_list.save()
        for candidates_list in self.agent_substitutes.filter(is_frozen=False):
            candidates_list.save()

    def get_user(self):
        return self.user_set.first()

    @property
    def display_name(self):
        """
        Uživatelem preferované jméno pro zobrazení na systémech strany. Bez titulů.
        """
        display = make_name([self.display_first_name, self.display_last_name])
        official = make_name([self.official_first_name, self.official_last_name])
        if self.is_display_name_approved:
            return display or official or f"bezejmenný {self.id}"
        return official or f"bezejmenný {self.id}"

    @property
    def official_name(self):
        """
        Úřední jméno s tituly. Např. na kandidátní listiny.
        """
        parts = [
            self.degree_before_name,
            self.official_first_name,
            self.official_last_name,
        ]
        return make_name(parts, self.degree_after_name) or f"bezejmenný {self.id}"

    @property
    def has_pseudonym(self):
        return self.official_name != self.display_name

    def can_event_happen(self, event):
        if self.is_membership_banned and event == PersonEvent.Event.MEMBERSHIP_BAN:
            return False
        if (
            not self.is_membership_banned
            and event == PersonEvent.Event.MEMBERSHIP_BAN_END
        ):
            return False
        if self.is_supporter_banned and event == PersonEvent.Event.SUPPORTER_BAN:
            return False
        if (
            not self.is_supporter_banned
            and event == PersonEvent.Event.SUPPORTER_BAN_END
        ):
            return False
        if not self.is_guest_member and event == PersonEvent.Event.GUEST_MEMBERSHIP_END:
            return False
        return self.status in EVENT_RESTRICTIONS[event]

    @property
    def can_apply_for_supporter(self):
        return (
            self.can_event_happen(PersonEvent.Event.SUPPORTER_APPLIED)
            and not self.is_supporter_banned
        )

    @property
    def can_apply_for_membership(self):
        return (
            self.can_event_happen(PersonEvent.Event.MEMBERSHIP_APPLIED)
            and not self.is_membership_banned
        )

    @property
    def can_change_home_team(self):
        return self.status == Person.Status.PERSON

    def home_team_full_name(self):
        return self.home_team.full_name() if self.home_team else ""

    @property
    def is_supporter(self):
        return self.status == Person.Status.SUPPORTER

    @property
    def is_supporter_like(self):
        return self.status in [
            Person.Status.SUPPORTER,
            Person.Status.SUSPENDED_SUPPORTER,
        ]

    @property
    def is_member(self):
        return self.status == Person.Status.MEMBER

    @property
    def is_member_like(self):
        return self.status in [Person.Status.MEMBER, Person.Status.SUSPENDED_MEMBER]

    @property
    def is_guest_member(self):
        return self.guest_team_id is not None

    @property
    def is_visible_in_directory(self):
        return any((self.is_member_like, self.is_supporter_like))

    @property
    def is_candidate(self):
        return self.candidate_set.exists()

    @property
    def forum_profile_url(self):
        return f"{settings.FORUM_PROFILE_URL}{self.forum_id}"

    @staticmethod
    def get_related_ordering(related_name="person"):
        """
        Helper function for making ordering rules for ordering by person in
        related models.
        """
        return [
            Coalesce(
                f"{related_name}__display_last_name",
                f"{related_name}__official_last_name",
            ),
            Coalesce(
                f"{related_name}__display_first_name",
                f"{related_name}__official_first_name",
            ),
            f"{related_name}__id",
        ]

    def payment_instructions(self):
        if self.region:
            specific_symbol = self.region.people_db_id
            note = f"členský příspěvek, {self.display_name}, {self.region}"
        else:
            specific_symbol = 0
            note = f"členský příspěvek, {self.display_name}"
        return {
            "last_payment": self.last_payment,
            "next_payment": self.next_payment,
            "variable_symbol": self.forum_id,
            "specific_symbol": specific_symbol,
            "note": note,
            "account_number": settings.PAYMENTS_ACCOUNT_NUMBER,
        }

    @property
    def pirate_email(self):
        if self.is_member_like:
            return f"{self.username_clean}@{settings.EMAIL_DOMAIN}"
        return None

    @property
    def first_available_email(self):
        return self.contact_email or self.pirate_email or self.registration_email

    @cached_property
    def is_suspended_by_payment(self):
        if self.status == Person.Status.SUSPENDED_MEMBER:
            state = PersonEvent.determine_state(PersonEvent.get_events_list(self))
            return state["active_suspension_payment"]
        return False

    @classmethod
    def status_marks_info(cls):
        info = []
        for status in cls.Status:
            info.append(
                format_html(
                    '<span style="color: #{};">{} {}</span>',
                    cls.STATUS_COLORS[status],
                    cls.STATUS_MARKS[status],
                    status.label,
                )
            )
        return "Status osoby: &nbsp;" + " &nbsp;&nbsp; ".join(info)

    @property
    def permanent_address_in_line(self):
        zip_city = " ".join(
            p for p in (self.permanent_address_zip, self.permanent_address_city) if p
        )
        parts = [self.permanent_address_name, self.permanent_address_street, zip_city]
        return ", ".join(p for p in parts if p)

    @cached_property
    def profile_photo(self):
        profile = (
            self.profile_set.live()
            .exclude(Q(photo="") | Q(photo=None))
            .only("photo")
            .order_by("kind")
            .first()
        )
        return profile.photo if profile else None

    def reset_smtp_password(self):
        password, hash = make_smtp_password()
        self.smtp_password = hash
        self._change_reason = "reset hesla na SMTP"
        self.save()
        return password

    # pomocné funkce pro admin

    @admin.display(description="status", ordering="status")
    def colored_status(self):
        return format_html(
            '<span style="color: #{};">{} {}</span>',
            self.STATUS_COLORS[self.status],
            self.STATUS_MARKS[self.status],
            self.get_status_display(),
        )

    def status_mark(self):
        return format_html(
            '<span style="color: #{};">{}</span>',
            self.STATUS_COLORS[self.status],
            self.STATUS_MARKS[self.status],
        )

    def change_link(self):
        url = reverse("admin:people_person_change", args=(self.id,))
        return format_html('{} <a href="{}">{}</a>', self.status_mark(), url, self)

    def name_with_status_mark(self):
        return format_html("{} {}", self.status_mark(), self)

    @admin.display(description="ID ve fóru", ordering="forum_id")
    def forum_link(self):
        if self.forum_id:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                self.forum_profile_url,
                self.forum_id,
            )
        return "-"

    @admin.display(description="zákaz žádat o členství")
    def is_membership_banned_alt(self):
        return bool_icon_alt(self.is_membership_banned)

    @admin.display(description="zákaz žádat o RegP")
    def is_supporter_banned_alt(self):
        return bool_icon_alt(self.is_supporter_banned)


class MemberProxy(Person):
    class Meta:
        proxy = True
        verbose_name = "člen"
        verbose_name_plural = "členové"


class SupporterProxy(Person):
    class Meta:
        proxy = True
        verbose_name = "RegP"
        verbose_name_plural = "RegP"


class PersonEvent(models.Model):
    """
    Záznamy událostí, které obvykle mají vliv na status osoby.
    """

    class Event(models.TextChoices):
        REGISTRATION = "registration", "registrace"
        VERIFICATION_APPLIED = "verification_applied", "ověření - žádost"
        VERIFICATION_DONE = "verification_done", "ověření - provedeno"
        VERIFICATION_CANCELLED = "verification_cancelled", "ověření - storno"
        SUPPORTER_APPLIED = "supporter_applied", "RegP - žádost"
        SUPPORTER_ACCEPTED = "supporter_accepted", "RegP - přijetí"
        SUPPORTER_BEGIN = "supporter_begin", "RegP - vznik"
        SUPPORTER_END_UNVERIFIED = (
            "supporter_end_unverified",
            "RegP - ukončení neověřen",
        )
        SUPPORTER_END = "supporter_end", "RegP - ukončení"
        SUPPORTER_BAN = "supporter_ban", "RegP - zákaz"
        SUPPORTER_BAN_END = "supporter_ban_end", "RegP - konec zákazu"
        SUPPORTER_SUSPENSION_BEGIN = "supporter_suspension_begin", "PozRegP - začátek"
        SUPPORTER_SUSPENSION_END = "supporter_suspension_end", "PozRegP - konec"
        MEMBERSHIP_APPLIED = "membership_applied", "členství - žádost"
        MEMBERSHIP_ACCEPTED = "membership_accepted", "členství - přijetí"
        MEMBERSHIP_APPLICATION = "membership_application", "členství - přihláška"
        MEMBERSHIP_BEGIN = "membership_begin", "členství - vznik"
        MEMBERSHIP_END = "membership_end", "členství - ukončení"
        MEMBERSHIP_EXPULSED = "membership_expulsed", "členství - vyloučení"
        MEMBERSHIP_BAN = "membership_ban", "členství - zákaz"
        MEMBERSHIP_BAN_END = "membership_ban_end", "členství - konec zákazu"
        SUSPENSION_BEGIN = "suspension_begin", "PozČ - začátek"
        SUSPENSION_END = "suspension_end", "PozČ - konec"
        SUSPENSION_PAYMENT = "suspension_payment", "PozČ - platba"
        SUSPENSION_PAYMENT_END = "suspension_payment_end", "PozČ - platba konec"
        GUEST_MEMBERSHIP_BEGIN = "guest_membership_begin", "hostování - začátek"
        GUEST_MEMBERSHIP_END = "guest_membership_end", "hostování - konec"
        PAYMENT_RECEIVED = "payment_received", "platba - přijata"
        PAYMENT_PAIRED = "payment_paired", "platba - spárována"
        PAYMENT_NOTIFICATION = "payment_notification", "platba - notifikace"
        PAYMENT_REMINDER = "payment_reminder", "platba - upomínka"
        TRANSFER = "transfer", "změna domácího sdružení"
        DEATH = "death", "úmrtí"

    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    event = models.CharField("událost", max_length=30, choices=Event.choices)
    date = models.DateField("datum")
    note = models.CharField("poznámka", max_length=255, null=True, blank=True)
    is_auto = models.BooleanField("auto")
    set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="vytvořil",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    is_processed = models.BooleanField("zpracována", default=False)

    class Meta:
        verbose_name = "událost"
        verbose_name_plural = "události"
        ordering = ("-date", "-created_at")
        permissions = [
            ("transfer_person", "Může přesunout osobu do jiného sdružení"),
            ("manage_guest_membership", "Může nastavit a rušit hostující členy"),
        ]

    def __str__(self):
        return f"PersonEvent {self.id}"

    def _process_person_changes(self):
        """
        Vyhodnotí a provede změny v modelu osoby na základě události.
        """
        state = self.determine_state(self.get_events_list(self.person))
        changed = False

        if self.person.status != state["status"]:
            self.person.status = state["status"]
            changed = True

        if self.person.is_verified != state["is_verified"]:
            self.person.is_verified = state["is_verified"]
            changed = True

        if self.person.is_membership_banned != state["is_membership_banned"]:
            self.person.is_membership_banned = state["is_membership_banned"]
            changed = True

        if self.person.is_supporter_banned != state["is_supporter_banned"]:
            self.person.is_supporter_banned = state["is_supporter_banned"]
            changed = True

        if self.person.can_be_contacted and not state["can_be_contacted"]:
            self.person.can_be_contacted = state["can_be_contacted"]
            changed = True

        if self.event == PersonEvent.Event.MEMBERSHIP_BEGIN:
            self.person.next_payment = self.date + relativedelta(years=1)
            changed = True

        if self.event in [
            PersonEvent.Event.MEMBERSHIP_END,
            PersonEvent.Event.MEMBERSHIP_EXPULSED,
        ]:
            self.person.last_payment = None
            self.person.next_payment = None
            changed = True

        if self.person.is_guest_member and not state["is_guest_member"]:
            self.person.guest_team = None
            changed = True

        if changed:
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

    def _process_auto_events(self):
        """
        Vyhodnotí a vygeneruje automatické události na základě předchozích událostí.
        """
        if self.event == PersonEvent.Event.SUPPORTER_ACCEPTED:
            # už je ověřen? tak je to RegP
            if self.person.is_verified:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.SUPPORTER_BEGIN,
                    is_auto=True,
                    note=NOTE_SUPPORTER_BEGIN,
                )

        elif self.event == PersonEvent.Event.VERIFICATION_DONE:
            # nebyl zrovna ověřen zájemce o RegP?
            if self.person.status == Person.Status.PERSON:
                events = PersonEvent.get_events_list(self.person)
                state = PersonEvent.determine_state(events)
                if state["valid_supporter_acceptation"]:
                    PersonEvent.objects.create(
                        person=self.person,
                        date=self.date,
                        event=PersonEvent.Event.SUPPORTER_BEGIN,
                        is_auto=True,
                        note=NOTE_SUPPORTER_BEGIN,
                    )

        elif self.event == PersonEvent.Event.VERIFICATION_CANCELLED:
            # ověření je podmínka RegP
            if self.person.status == Person.Status.SUPPORTER:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.SUPPORTER_END_UNVERIFIED,
                    is_auto=True,
                    note=NOTE_SUPPORTER_END_UNVERIFIED,
                )

        elif self.event == PersonEvent.Event.PAYMENT_PAIRED:
            events = PersonEvent.get_events_list(self.person)
            state = PersonEvent.determine_state(events)

            # nemá pozastavené členství kvůli platbě?
            if self.person.status == Person.Status.SUSPENDED_MEMBER:
                if state["active_suspension_payment"]:
                    PersonEvent.objects.create(
                        person=self.person,
                        date=self.date,
                        event=PersonEvent.Event.SUSPENSION_PAYMENT_END,
                        is_auto=True,
                        note=NOTE_SUSPENSION_PAYMENT_END,
                    )

            # nesplňuje podmínky členství?
            elif self.person.status != Person.Status.MEMBER:
                if (
                    state["valid_membership_application"]
                    and state["valid_membership_acceptation"]
                ):
                    PersonEvent.objects.create(
                        person=self.person,
                        date=self.date,
                        event=PersonEvent.Event.MEMBERSHIP_BEGIN,
                        is_auto=True,
                        note=NOTE_MEMBERSHIP_BEGIN,
                    )

        elif self.event == PersonEvent.Event.MEMBERSHIP_ACCEPTED:
            events = PersonEvent.get_events_list(self.person)
            state = PersonEvent.determine_state(events)
            if state["valid_membership_application"] and state["valid_payment"]:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.MEMBERSHIP_BEGIN,
                    is_auto=True,
                    note=NOTE_MEMBERSHIP_BEGIN,
                )

        elif self.event == PersonEvent.Event.MEMBERSHIP_APPLICATION:
            events = PersonEvent.get_events_list(self.person)
            state = PersonEvent.determine_state(events)
            if state["valid_membership_acceptation"] and state["valid_payment"]:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.MEMBERSHIP_BEGIN,
                    is_auto=True,
                    note=NOTE_MEMBERSHIP_BEGIN,
                )

        elif self.event == PersonEvent.Event.MEMBERSHIP_EXPULSED:
            PersonEvent.objects.create(
                person=self.person,
                date=self.date,
                event=PersonEvent.Event.SUPPORTER_BAN,
                is_auto=True,
                note=NOTE_MEMBERSHIP_EXPULSED,
            )
            PersonEvent.objects.create(
                person=self.person,
                date=self.date,
                event=PersonEvent.Event.MEMBERSHIP_BAN,
                is_auto=True,
                note=NOTE_MEMBERSHIP_EXPULSED,
            )

    def save(self, *args, **kwargs):
        adding = self._state.adding
        if adding and not self.person.can_event_happen(self.event):
            raise ValueError(
                f"Nepovolená událost '{self.get_event_display()}' pro osobu ID "
                f"'{self.person.id}' se statusem '{self.person.get_status_display()}'"
            )

        if (
            self.event == PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN
            and not self.person.guest_team
        ):
            raise ValueError(
                f"Can't process guest membership begin. Missing guest team for person: {self.person}"
            )

        super().save(*args, **kwargs)

        if adding:
            self._process_person_changes()
            self._process_auto_events()
            process_team_membership(self)
            send_person_event_notifications(self)

    @classmethod
    def get_events_list(cls, person):
        """
        Vrátí seznam eventů od nejstaršího.
        """
        return list(
            cls.objects.filter(person=person)
            .order_by("date", "created_at", "-id")
            .values_list("event", flat=True)
        )

    @staticmethod
    def determine_state(events):
        """
        Dle historie eventů vyhodnotí očekávaný state osoby.
        """
        state = {
            "status": Person.Status.PERSON,
            "is_verified": False,
            "is_membership_banned": False,
            "is_supporter_banned": False,
            "valid_supporter_acceptation": False,
            "valid_membership_acceptation": False,
            "valid_membership_application": False,
            "valid_payment": False,
            "is_former_supporter": False,
            "active_suspension_payment": False,
            "active_suspension_other": False,
            "can_be_contacted": True,
            "is_guest_member": False,
        }

        for event in events:
            if event == PersonEvent.Event.VERIFICATION_DONE:
                state["is_verified"] = True

            elif event == PersonEvent.Event.VERIFICATION_CANCELLED:
                state["is_verified"] = False

            elif event == PersonEvent.Event.MEMBERSHIP_ACCEPTED:
                state["valid_membership_acceptation"] = True

            elif event == PersonEvent.Event.MEMBERSHIP_APPLICATION:
                state["valid_membership_application"] = True

            elif event == PersonEvent.Event.MEMBERSHIP_BEGIN:
                state["status"] = Person.Status.MEMBER

            elif event == PersonEvent.Event.MEMBERSHIP_END:
                state["status"] = Person.Status.PERSON
                state["valid_membership_acceptation"] = False
                state["valid_membership_application"] = False
                state["valid_payment"] = False
                state["is_guest_member"] = False

            elif event == PersonEvent.Event.MEMBERSHIP_EXPULSED:
                state["status"] = Person.Status.PERSON
                state["valid_membership_acceptation"] = False
                state["valid_membership_application"] = False
                state["valid_payment"] = False
                state["is_guest_member"] = False

            elif event == PersonEvent.Event.MEMBERSHIP_BAN:
                state["is_membership_banned"] = True
                state["valid_membership_acceptation"] = False
                state["valid_membership_application"] = False

            elif event == PersonEvent.Event.MEMBERSHIP_BAN_END:
                state["is_membership_banned"] = False

            elif event == PersonEvent.Event.SUPPORTER_ACCEPTED:
                state["valid_supporter_acceptation"] = True

            elif event == PersonEvent.Event.SUPPORTER_BEGIN:
                state["status"] = Person.Status.SUPPORTER
                state["is_former_supporter"] = True

            elif event == PersonEvent.Event.SUPPORTER_END_UNVERIFIED:
                state["status"] = Person.Status.PERSON
                state["is_former_supporter"] = False

            elif event == PersonEvent.Event.SUPPORTER_END:
                state["status"] = Person.Status.PERSON
                state["valid_supporter_acceptation"] = False
                state["is_former_supporter"] = False

            elif event == PersonEvent.Event.SUPPORTER_BAN:
                state["is_supporter_banned"] = True
                state["valid_supporter_acceptation"] = False

            elif event == PersonEvent.Event.SUPPORTER_BAN_END:
                state["is_supporter_banned"] = False

            elif event == PersonEvent.Event.SUPPORTER_BAN:
                state["is_supporter_banned"] = True
                state["valid_supporter_acceptation"] = False

            elif event == PersonEvent.Event.SUSPENSION_BEGIN:
                state["status"] = Person.Status.SUSPENDED_MEMBER
                state["active_suspension_other"] = True

            elif event == PersonEvent.Event.SUSPENSION_PAYMENT:
                state["status"] = Person.Status.SUSPENDED_MEMBER
                state["active_suspension_payment"] = True

            elif event == PersonEvent.Event.SUSPENSION_END:
                state["active_suspension_other"] = False
                if not state["active_suspension_payment"]:
                    state["status"] = Person.Status.MEMBER

            elif event == PersonEvent.Event.SUSPENSION_PAYMENT_END:
                state["active_suspension_payment"] = False
                if not state["active_suspension_other"]:
                    state["status"] = Person.Status.MEMBER

            elif event == PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN:
                state["status"] = Person.Status.SUSPENDED_SUPPORTER

            elif event == PersonEvent.Event.SUPPORTER_SUSPENSION_END:
                state["status"] = Person.Status.SUPPORTER

            elif event == PersonEvent.Event.DEATH:
                state["status"] = Person.Status.DEAD
                state["can_be_contacted"] = False
                state["is_guest_member"] = False

            elif event == PersonEvent.Event.PAYMENT_PAIRED:
                state["valid_payment"] = True

            elif event == PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN:
                state["is_guest_member"] = True

            elif event == PersonEvent.Event.GUEST_MEMBERSHIP_END:
                state["is_guest_member"] = False

        return state


class PersonEventSyncProxy(PersonEvent):
    class Meta:
        proxy = True
        verbose_name = "událost - do fóra"
        verbose_name_plural = "události - do fóra"


_any_status = {
    Person.Status.PERSON,
    Person.Status.SUPPORTER,
    Person.Status.MEMBER,
    Person.Status.SUSPENDED_MEMBER,
    Person.Status.SUSPENDED_SUPPORTER,
    Person.Status.DEAD,
}

_any_but_dead_statuses = {
    Person.Status.PERSON,
    Person.Status.SUPPORTER,
    Person.Status.MEMBER,
    Person.Status.SUSPENDED_MEMBER,
    Person.Status.SUSPENDED_SUPPORTER,
}


# tohle je důležité, tak na to nesahej pokud nemáš vážný důvod (např. se změnily
# předpisy a něco má fungovat fundamentálně jinak)
EVENT_RESTRICTIONS = {
    PersonEvent.Event.REGISTRATION: {Person.Status.PERSON},
    PersonEvent.Event.VERIFICATION_APPLIED: _any_but_dead_statuses,
    PersonEvent.Event.VERIFICATION_DONE: _any_but_dead_statuses,
    PersonEvent.Event.VERIFICATION_CANCELLED: _any_but_dead_statuses,
    PersonEvent.Event.SUPPORTER_APPLIED: {Person.Status.PERSON},
    PersonEvent.Event.SUPPORTER_ACCEPTED: {Person.Status.PERSON},
    PersonEvent.Event.SUPPORTER_BEGIN: {Person.Status.PERSON},
    PersonEvent.Event.SUPPORTER_END_UNVERIFIED: {
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    },
    PersonEvent.Event.SUPPORTER_END: {
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    },
    PersonEvent.Event.SUPPORTER_BAN: _any_but_dead_statuses,
    PersonEvent.Event.SUPPORTER_BAN_END: _any_but_dead_statuses,
    PersonEvent.Event.SUPPORTER_SUSPENSION_BEGIN: {Person.Status.SUPPORTER},
    PersonEvent.Event.SUPPORTER_SUSPENSION_END: {Person.Status.SUSPENDED_SUPPORTER},
    PersonEvent.Event.MEMBERSHIP_APPLIED: {
        Person.Status.PERSON,
        Person.Status.SUPPORTER,
    },
    PersonEvent.Event.MEMBERSHIP_ACCEPTED: {
        Person.Status.PERSON,
        Person.Status.SUPPORTER,
    },
    PersonEvent.Event.MEMBERSHIP_APPLICATION: {
        Person.Status.PERSON,
        Person.Status.SUPPORTER,
    },
    PersonEvent.Event.MEMBERSHIP_BEGIN: {Person.Status.PERSON, Person.Status.SUPPORTER},
    PersonEvent.Event.MEMBERSHIP_END: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.MEMBERSHIP_EXPULSED: _any_but_dead_statuses,
    PersonEvent.Event.MEMBERSHIP_BAN: _any_but_dead_statuses,
    PersonEvent.Event.MEMBERSHIP_BAN_END: _any_but_dead_statuses,
    PersonEvent.Event.SUSPENSION_BEGIN: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.SUSPENSION_END: {Person.Status.SUSPENDED_MEMBER},
    PersonEvent.Event.SUSPENSION_PAYMENT: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.SUSPENSION_PAYMENT_END: {Person.Status.SUSPENDED_MEMBER},
    PersonEvent.Event.GUEST_MEMBERSHIP_BEGIN: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.GUEST_MEMBERSHIP_END: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.PAYMENT_RECEIVED: _any_status,
    PersonEvent.Event.PAYMENT_PAIRED: _any_but_dead_statuses,
    PersonEvent.Event.PAYMENT_NOTIFICATION: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.PAYMENT_REMINDER: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
    },
    PersonEvent.Event.TRANSFER: _any_but_dead_statuses,
    PersonEvent.Event.DEATH: _any_but_dead_statuses,
}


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
    person = models.ForeignKey(Person, on_delete=models.CASCADE)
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
        status = email.send()

        self.sent_at = now()
        self.expires_at = email_change_expiration()
        self.save()

        return status == 1


class PersonTagsLog(models.Model):
    """
    Model pro logování změn v tagování osob.

    Loguje se pomocí signálu m2m_changed a handleru `log_tags_changes`.
    """

    class Event(models.TextChoices):
        ADD = "add", "přidání"
        REMOVE = "remove", "odebrání"

    TAGS_SCHEMA = {
        "type": "list",
        "default": [],
        "items": {
            "type": "dict",
            "title": "tag",
            "keys": {
                "id": {"type": "integer", "title": "id"},
                "name": {"type": "string", "title": "název"},
            },
        },
    }

    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    event = models.CharField(
        "událost", max_length=10, choices=Event.choices, db_index=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="uživatel",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    as_role = models.CharField("v roli", max_length=255, null=True, blank=True)
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.CASCADE)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    tag_ids = ArrayField(models.IntegerField())
    # denormalized tag names for future reference if tag object gets deleted
    tag_names = JSONField("tagy", schema=TAGS_SCHEMA)

    class Meta:
        verbose_name = "log změny tagů osoby"
        verbose_name_plural = "logy změn tagů osob"
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        self.as_role = self.user.get_active_group().name if self.user else None
        if self._state.adding:
            tag_cls = self.content_type.model_class()
            tags = tag_cls.objects.filter(id__in=self.tag_ids)
            self.tag_names = [{"id": t.id, "name": t.name} for t in tags]
        super().save(*args, **kwargs)

    def get_tags(self):
        tag_cls = self.content_type.model_class()
        objs = {t.id: t for t in tag_cls.objects.filter(id__in=self.tag_ids)}
        return [
            {"id": t["id"], "name": t["name"], "obj": objs.get(t["id"], None)}
            for t in self.tag_names
        ]

    @admin.display(description="uživatel")
    def user_info(self):
        return format_html(
            '{} <span style="color: #{};">({})</span>',
            self.user,
            Color.GREY,
            self.as_role,
        )


def log_tags_changes(sender, instance, action, **kwargs):
    if not kwargs["pk_set"]:
        return

    if action == "post_add":
        event = PersonTagsLog.Event.ADD
    elif action == "post_remove":
        event = PersonTagsLog.Event.REMOVE
    else:
        return

    # _history_user attribute comes from django-simple-history
    user = getattr(instance, "_history_user", None)
    content_type = ContentType.objects.get_for_model(kwargs["model"])
    PersonTagsLog.objects.create(
        event=event,
        person=instance,
        user=user,
        content_type=content_type,
        tag_ids=list(kwargs["pk_set"]),
    )


m2m_changed.connect(
    log_tags_changes,
    sender=Person.problem_tags.through,
    dispatch_uid="log_tag_changes_problem_tags",
)
