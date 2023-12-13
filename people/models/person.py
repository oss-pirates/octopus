from datetime import date
from functools import cached_property

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import admin
from django.contrib.postgres.lookups import Unaccent
from django.db import models
from django.db.models import Q
from django.db.models.functions import Coalesce
from django.db.models.signals import m2m_changed
from django.urls import reverse
from django.utils.html import format_html
from taggit.managers import TaggableManager

from emails.automation import update_person_email_aliases
from emails.models import EmailAccount
from emails.utils import make_email_account_password, make_pirate_email
from octopus.utils import Color, bool_icon_alt
from shared.utils import FieldChangeMixin

from ..managers import PersonQuerySet
from ..utils import ProxyAwareHistoricalRecords, make_name
from .tags import (
    PersonInterestTags,
    PersonNalodeniTags,
    PersonProblemTags,
    PersonSkillTags,
    PersonSystemTags,
    log_tags_changes,
)


class Person(FieldChangeMixin, models.Model):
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
    is_active = models.BooleanField("aktivní účet", default=False)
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
    contact_by_koks = models.BooleanField("možno kontaktovat - KoKS", default=False)
    contact_for_donations = models.BooleanField(
        "možno kontaktovat - dary", default=False
    )
    sms_notifications = models.BooleanField("SMS upozornění na hlasování", default=True)
    sms_for_cf = models.BooleanField("mimořádné SMS pro CF", default=True)
    sms_informations = models.BooleanField("informační SMS", default=False)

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
    # denormalizovaný pirátský email
    pirate_email = models.EmailField("pirátský email", null=True, blank=True)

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
    mailtrain_id = models.IntegerField(
        "Mailtrain ID", unique=True, null=True, blank=True
    )
    codimd_id = models.CharField(
        "CodiMD ID", max_length=40, unique=True, null=True, blank=True
    )
    nalodeni_db_id = models.IntegerField(
        "ID v databázi Nalodění", unique=True, null=True, blank=True
    )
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
    interest_tags = TaggableManager(
        "zájmy", through=PersonInterestTags, blank=True, help_text=""
    )
    skill_tags = TaggableManager(
        "dovednosti", through=PersonSkillTags, blank=True, help_text=""
    )
    nalodeni_tags = TaggableManager(
        "tagy z nalodění", through=PersonNalodeniTags, blank=True, help_text=""
    )

    history = ProxyAwareHistoricalRecords(table_name="people_historicalperson")

    objects = PersonQuerySet.as_manager()

    class Meta:
        verbose_name = "osoba"
        verbose_name_plural = "lidé"
        ordering = (
            Unaccent(Coalesce("display_last_name", "official_last_name")),
            Unaccent(Coalesce("display_first_name", "official_first_name")),
            "id",
        )
        permissions = [
            ("approve_display_name", "Může schválit zobrazované jméno"),
            ("change_person_username", "Může změnit username"),
            ("anonymize_person_in_systems", "Může anonymizovat osobu v systémech"),
            ("delete_person_from_systems", "Může smazat osobu ze systémů"),
            ("deactivate_person", "Může daktivovat osobu"),
        ]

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

        if self.pirate_email:
            self.contact_email = self.pirate_email
            self.contact_email_visibility = Person.Visibility.SHOW_TO_ANYONE

        super().save(*args, **kwargs)

        self._update_related_candidates()
        self._update_related_agents()
        self._update_related_user()

        if self.field_has_changed("registration_email"):
            update_person_email_aliases(self)

    def save_without_historical_record(self, *args, **kwargs):
        self.skip_history_when_saving = True
        try:
            self.save(*args, **kwargs)
        finally:
            del self.skip_history_when_saving

    def _update_related_user(self):
        user = self.get_user()
        if user:
            changed = False
            if self.first_name and user.first_name != self.first_name:
                user.first_name = self.first_name
                changed = True
            if self.last_name and user.last_name != self.last_name:
                user.last_name = self.last_name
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
    def first_name(self):
        if self.display_first_name and self.is_display_name_approved:
            return self.display_first_name
        return self.official_first_name

    @property
    def last_name(self):
        if self.display_last_name and self.is_display_name_approved:
            return self.display_last_name
        return self.official_last_name

    @property
    def display_name(self):
        """
        Uživatelem preferované jméno pro zobrazení na systémech strany. Bez titulů.
        """
        name = make_name([self.first_name, self.last_name])
        return name or f"bezejmenný {self.id}"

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
        # NOQA circular imports
        from .person_event import EVENT_RESTRICTIONS, PersonEvent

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
        from .person_event import PersonEvent  # NOQA circular imports

        return (
            self.can_event_happen(PersonEvent.Event.SUPPORTER_APPLIED)
            and not self.is_supporter_banned
        )

    @property
    def can_apply_for_membership(self):
        from .person_event import PersonEvent  # NOQA circular imports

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

    def get_pirate_email_account(self):
        accounts = list(
            self.emailaccount_set.filter(
                domain__name=settings.EMAIL_DOMAIN, is_active=True
            )
        )
        if not accounts:
            return None
        if len(accounts) == 1:
            return accounts[0]
        for acc in accounts:
            if acc.email == make_pirate_email(self):
                return acc
        for acc in accounts:
            if acc.type == acc.Type.MAILBOX:
                return acc
        return accounts[0]

    def update_pirate_email(self):
        account = self.get_pirate_email_account()
        changed = False

        if not account and self.pirate_email:
            self.pirate_email = None
            self.contact_email = None
            self.contact_email_visibility = Person.Visibility.SHOW_TO_ADMINISTRATION
            self.save()
            changed = True

        if account and self.pirate_email != account.email:
            self.pirate_email = account.email
            self.contact_email = self.pirate_email
            self.contact_email_visibility = Person.Visibility.SHOW_TO_ANYONE
            self.save()
            changed = True

        if changed:
            for account in EmailAccount.objects.filter(group__membership__person=self):
                account.refresh_group_alias_targets()

    @property
    @admin.display(description="email")
    def first_available_email(self):
        return self.contact_email or self.pirate_email or self.registration_email

    @cached_property
    def is_suspended_by_payment(self):
        from .person_event import PersonEvent  # NOQA circular imports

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
        password, hash = make_email_account_password()
        self.smtp_password = hash
        self._change_reason = "reset hesla na SMTP"
        self.save()

        # TODO remove after migration to email accounts
        for account in self.emailaccount_set.filter(
            is_active=True, has_smtp=True, email=make_pirate_email(self)
        ):
            account.password = hash
            account._change_reason = "reset hesla na SMTP"
            account.save()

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

    @admin.display(description="osoba")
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

    @admin.display(description="věk")
    def age(self):
        if self.birth_date:
            delta = relativedelta(date.today(), self.birth_date)
            return delta.years
        return "-"


class MemberProxy(Person):
    history = ProxyAwareHistoricalRecords(table_name="people_historicalperson")

    class Meta:
        proxy = True
        verbose_name = "člen"
        verbose_name_plural = "členové"


class SupporterProxy(Person):
    history = ProxyAwareHistoricalRecords(table_name="people_historicalperson")

    class Meta:
        proxy = True
        verbose_name = "RegP"
        verbose_name_plural = "RegP"


class NewPersonProxy(Person):
    history = ProxyAwareHistoricalRecords(table_name="people_historicalperson")

    class Meta:
        proxy = True
        verbose_name = "nově registrovaný"
        verbose_name_plural = "nově registrovaní"
        ordering = None


class PersonContactsProxy(Person):
    history = ProxyAwareHistoricalRecords(table_name="people_historicalperson")

    class Meta:
        proxy = True
        verbose_name = "kontakty"
        verbose_name_plural = "kontakty"


m2m_changed.connect(
    log_tags_changes,
    sender=Person.problem_tags.through,
    dispatch_uid="log_tag_changes_problem_tags",
)

m2m_changed.connect(
    log_tags_changes,
    sender=Person.interest_tags.through,
    dispatch_uid="log_tag_changes_interest_tags",
)

m2m_changed.connect(
    log_tags_changes,
    sender=Person.skill_tags.through,
    dispatch_uid="log_tag_changes_skill_tags",
)
