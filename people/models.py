from django.conf import settings
from django.db import models
from simple_history.models import HistoricalRecords


class Person(models.Model):
    """
    Model reprezentující (meta)fyzickou osobu.
    """

    ORDINARY = "ordinary"
    SUPPORTER = "supporter"
    MEMBER = "member"
    SUSPENDED = "suspended"
    DEAD = "dead"

    STATUS_CHOICES = (
        (ORDINARY, "kdokoliv"),
        (SUPPORTER, "registrovaný příznivec"),
        (MEMBER, "člen"),
        (SUSPENDED, "pozastavené členství"),
        (DEAD, "nežije"),
    )

    NO = "no"
    YES = "yes"
    SCAN = "scan"

    APPLICATION_CHOICES = (
        (NO, "ne"),
        (YES, "ano"),
        (SCAN, "scan"),
    )

    MALE = "M"
    FEMALE = "F"
    NONBINARY = "X"

    GENDER_CHOICES = (
        (MALE, "muž"),
        (FEMALE, "žena"),
        (NONBINARY, "nebinární"),
    )

    SHOW_TO_ADMINISTRATION = 10
    SHOW_TO_MEMBERS = 20
    SHOW_TO_SUPPORTERS = 30
    SHOW_TO_LOGGED_IN = 40
    SHOW_TO_ANYONE = 50

    VISIBILITY_CHOICES = (
        (SHOW_TO_ADMINISTRATION, "administrativa"),
        (SHOW_TO_MEMBERS, "administrativa a členové"),
        (SHOW_TO_SUPPORTERS, "administrativa, členové a registrovaní příznivci"),
        (SHOW_TO_LOGGED_IN, "kdokoliv přihlášený"),
        (SHOW_TO_ANYONE, "kdokoliv"),
    )

    # status

    status = models.CharField(
        "status", max_length=30, choices=STATUS_CHOICES, default=ORDINARY, db_index=True
    )
    is_verified = models.BooleanField("identita ověřena", default=False)
    note = models.TextField("poznámka", null=True, blank=True)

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
    degree_before_name = models.CharField(
        "tituly před jménem", max_length=255, null=True, blank=True
    )
    degree_after_name = models.CharField(
        "tituly za jménem", max_length=255, null=True, blank=True
    )
    birth_date = models.DateField("datum narození", null=True, blank=True)
    gender = models.CharField(
        "pohlaví", max_length=1, choices=GENDER_CHOICES, null=True, blank=True
    )
    citizenship = models.CharField("občanství", max_length=255, null=True, blank=True)
    occupation = models.CharField("povolání", max_length=255, null=True, blank=True)

    # kontaktní údaje

    registration_email = models.EmailField(
        "registrační email", unique=True, null=True, blank=True
    )
    contact_email = models.EmailField("kontaktní email", null=True, blank=True)
    contact_email_visibility = models.IntegerField(
        "viditelnost kontaktního emailu",
        choices=VISIBILITY_CHOICES,
        default=SHOW_TO_ADMINISTRATION,
    )
    phone = models.CharField("telefon", max_length=255, null=True, blank=True)
    phone_visibility = models.IntegerField(
        "viditelnost telefonu",
        choices=VISIBILITY_CHOICES,
        default=SHOW_TO_ADMINISTRATION,
    )
    databox_id = models.CharField(
        "ID datové schránky", max_length=255, null=True, blank=True
    )
    databox_id_visibility = models.IntegerField(
        "viditelnost ID datové schránky",
        choices=VISIBILITY_CHOICES,
        default=SHOW_TO_ADMINISTRATION,
    )
    permanent_address_name = models.CharField(
        "trvalá adresa jméno", max_length=255, null=True, blank=True
    )
    permanent_address_street = models.CharField(
        "trvalá adresa ulice a č.p.", max_length=255, null=True, blank=True
    )
    permanent_address_city = models.CharField(
        "trvalá adresa město", max_length=255, null=True, blank=True
    )
    permanent_address_zip = models.CharField(
        "trvalá adresa PSČ", max_length=255, null=True, blank=True
    )
    contact_address_name = models.CharField(
        "kontaktní adresa jméno", max_length=255, null=True, blank=True
    )
    contact_address_street = models.CharField(
        "kontaktní adresa ulice a č.p.", max_length=255, null=True, blank=True
    )
    contact_address_city = models.CharField(
        "kontaktní adresa město", max_length=255, null=True, blank=True
    )
    contact_address_zip = models.CharField(
        "kontaktní adresa PSČ", max_length=255, null=True, blank=True
    )
    contact_address_visibility = models.IntegerField(
        "viditelnost kontaktní adresy",
        choices=VISIBILITY_CHOICES,
        default=SHOW_TO_ADMINISTRATION,
    )

    # systémové údaje

    username = models.CharField(
        "uživatelské jméno", max_length=255, unique=True, null=True, blank=True
    )
    forum_id = models.IntegerField("ID ve fóru", unique=True, null=True, blank=True)
    people_db_id = models.IntegerField(
        "ID v databázi People", unique=True, null=True, blank=True
    )

    # info týkající členství

    application_exists = models.CharField(
        "existuje přihláška",
        max_length=10,
        choices=APPLICATION_CHOICES,
        default=NO,
    )
    last_payment = models.DateField("datum platby", null=True, blank=True)
    next_payment = models.DateField("příští platba", null=True, blank=True)

    # ostatní

    # TODO tohle je z People, konsolidovat s údaji z nalodění
    knowledge = models.CharField("znalosti", max_length=255, null=True, blank=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "osoba"
        verbose_name_plural = "lidé"

    def __str__(self):
        return f"Person {self.id}: {self.display_name}"

    @property
    def display_name(self):
        """
        Uživatelem preferované jméno pro zobrazení na systémech strany. Bez titulů.
        """
        display_names = [self.display_first_name, self.display_last_name]
        if any(display_names):
            return " ".join(name for name in display_names if name)

        official_names = [self.official_first_name, self.official_last_name]
        if any(official_names):
            return " ".join(name for name in official_names if name)

        return f"bezejmenný {self.id}"

    @property
    def official_name(self):
        """
        Úřední jméno s tituly. Např. na kandidátní listiny.
        """
        parts = [
            self.degree_before_name,
            self.official_first_name,
            self.official_last_name,
            self.degree_after_name,
        ]
        if any(parts):
            return " ".join(part for part in parts if part)

        return f"bezejmenný {self.id}"

    @property
    def can_apply_for_supporter(self):
        return self.status == self.ORDINARY

    @property
    def can_apply_for_membership(self):
        return self.status in [self.ORDINARY, self.SUPPORTER]


class PersonEvent(models.Model):
    """
    Záznamy událostí, které obvykle mají vliv na status osoby.
    """

    SUPPORTER_APPLICATION = "supporter_application"
    SUPPORTER_BEGIN = "supporter_begin"
    SUPPORTER_END = "supporter_end"
    SUPPORTER_END_REQUESTED = "supporter_end_requested"
    MEMBERSHIP_APPLICATION = "membership_application"
    MEMBERSHIP_VOTE = "membership_vote"
    MEMBERSHIP_BEGIN = "membership_begin"
    MEMBERSHIP_END = "membership_end"
    SUSPENSION_BEGIN = "suspension_begin"
    SUSPENSION_END = "suspension_end"
    NOTIFICATION_SENT = "notification_sent"
    REMINDER_SENT = "reminder_sent"
    REGISTRATION = "registration"
    VERIFICATION = "verification"
    VERIFICATION_CANCEL = "verification_cancel"
    DEATH = "death"

    EVENT_CHOICES = (
        (SUPPORTER_APPLICATION, "RegP - žádost"),
        (SUPPORTER_BEGIN, "RegP - vznik"),
        (SUPPORTER_END, "RegP - ukončení"),
        (SUPPORTER_END_REQUESTED, "RegP - ukončení na žádost"),
        (MEMBERSHIP_APPLICATION, "členství - žádost"),
        (MEMBERSHIP_VOTE, "členství - hlasování"),
        (MEMBERSHIP_BEGIN, "členství - vznik"),
        (MEMBERSHIP_END, "členství - ukončení"),
        (SUSPENSION_BEGIN, "pozastaveno - začátek"),
        (SUSPENSION_END, "pozastaveno - konec"),
        (NOTIFICATION_SENT, "notifikace platby"),
        (REMINDER_SENT, "upomínka platby"),
        (REGISTRATION, "registrace"),
        (VERIFICATION, "ověření identity"),
        (VERIFICATION_CANCEL, "storno ověření identity"),
        (DEATH, "úmrtí"),
    )

    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    event = models.CharField("událost", max_length=30, choices=EVENT_CHOICES)
    date = models.DateField("datum")
    note = models.CharField("poznámka", max_length=255, null=True, blank=True)
    is_system = models.BooleanField("systémová")
    set_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "událost osoby"
        verbose_name_plural = "události lidí"
        ordering = ("-date", "-created_at")

    def save(self, *args, **kwargs):
        if self.event == PersonEvent.SUPPORTER_APPLICATION:
            if not self.person.can_apply_for_supporter:
                # TODO
                raise ValueError()

        super().save(*args, **kwargs)

        if self.event == PersonEvent.VERIFICATION:
            self.person.is_verified = True
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

        if self.event == PersonEvent.VERIFICATION_CANCEL:
            self.person.is_verified = False
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

        if self.event == PersonEvent.SUPPORTER_BEGIN:
            self.person.status = Person.SUPPORTER
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

        if self.event == PersonEvent.SUPPORTER_END:
            self.person.status = Person.ORDINARY
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

        if self.event == PersonEvent.SUPPORTER_END_REQUESTED:
            self.person.status = Person.ORDINARY
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

        if self.event == PersonEvent.SUPPORTER_APPLICATION and self.person.is_verified:
            PersonEvent.objects.create(
                person=self.person,
                date=self.date,
                event=PersonEvent.SUPPORTER_BEGIN,
                is_system=True,
                note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
            )

        if (
            self.event == PersonEvent.VERIFICATION
            and self.person.status == Person.ORDINARY
        ):
            events = PersonEvent.get_events_list(self.person)
            if PersonEvent.SUPPORTER_APPLICATION in events:
                valid_application = True

                if PersonEvent.SUPPORTER_END_REQUESTED in events:
                    if events.index(PersonEvent.SUPPORTER_END_REQUESTED) < events.index(
                        PersonEvent.SUPPORTER_APPLICATION
                    ):
                        valid_application = False

                if valid_application:
                    PersonEvent.objects.create(
                        person=self.person,
                        date=self.date,
                        event=PersonEvent.SUPPORTER_BEGIN,
                        is_system=True,
                        note="Splněny podmínky registrovaného příznivce (žádost a ověření).",
                    )

        if (
            self.event == PersonEvent.VERIFICATION_CANCEL
            and self.person.status == Person.SUPPORTER
        ):
            PersonEvent.objects.create(
                person=self.person,
                date=self.date,
                event=PersonEvent.SUPPORTER_END,
                is_system=True,
                note="Zrušen status registrovaného příznivce na základě storna ověření identity.",
            )

    @classmethod
    def get_events_list(cls, person):
        """
        Vrátí seznam eventů od nejnovějšího.
        """
        return list(cls.objects.filter(person=person).values_list("event", flat=True))
