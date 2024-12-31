from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.db import models

from emails.automation import process_email_account
from notifications.process import send_person_event_notifications
from organization.automation import process_team_membership

from .person import Person

NOTE_SUPPORTER_BEGIN = "Splněny podmínky RegP (ověření a přijetí)."
NOTE_SUPPORTER_END_UNVERIFIED = (
    "Zrušen status RegP na základě storna ověření totožnosti."
)
NOTE_SUPPORTER_END_BY_MEMBERSHIP = "Ukončení RegP na základě vzniku členství."
NOTE_MEMBERSHIP_BEGIN = "Splněny podmínky členství (přijetí, přihláška a platba)."
NOTE_MEMBERSHIP_EXPULSED = "Na základě vyloučení člena."
NOTE_SUSPENSION_PAYMENT_END = "Obnova členství po zaplacení příspěvku."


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
        SUPPORTER_REJECTED = "supporter_rejected", "RegP - zamítnutí"
        SUPPORTER_END = "supporter_end", "RegP - ukončení"
        SUPPORTER_BAN = "supporter_ban", "RegP - zákaz"
        SUPPORTER_BAN_END = "supporter_ban_end", "RegP - konec zákazu"
        SUPPORTER_SUSPENSION_BEGIN = "supporter_suspension_begin", "PozRegP - začátek"
        SUPPORTER_SUSPENSION_END = "supporter_suspension_end", "PozRegP - konec"
        MEMBERSHIP_APPLIED = "membership_applied", "členství - žádost"
        MEMBERSHIP_ACCEPTED = "membership_accepted", "členství - přijetí"
        MEMBERSHIP_APPLICATION = "membership_application", "členství - potvrzení"
        MEMBERSHIP_BEGIN = "membership_begin", "členství - vznik"
        MEMBERSHIP_REJECTED = "membership_rejected", "členství - zamítnutí"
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
            (
                "transfer_person_limited",
                "Může přesunout osobu pouze se statusem osoba do jiného sdružení",
            ),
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

        if self.person.contact_by_koks and not state["contact_by_koks"]:
            self.person.contact_by_koks = state["contact_by_koks"]
            changed = True

        if self.person.contact_for_donations and not state["contact_for_donations"]:
            self.person.contact_for_donations = state["contact_for_donations"]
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

        if self.event == PersonEvent.Event.DEATH:
            self.person.is_active = False
            changed = True

        if self.person.is_guest_member and not state["is_guest_member"]:
            self.person.guest_team = None
            changed = True

        if changed:
            self.person._change_reason = f"Událost: {self.get_event_display()}"
            self.person.save()

    def _process_before_auto_events(self):
        """
        Vyhodnotí a vygeneruje automatické události předcházející událost.
        """
        if self.event == PersonEvent.Event.MEMBERSHIP_BEGIN:
            if self.person.status == Person.Status.SUPPORTER:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.SUPPORTER_END,
                    is_auto=True,
                    note=NOTE_SUPPORTER_END_BY_MEMBERSHIP,
                )

        elif self.event == PersonEvent.Event.MEMBERSHIP_END:
            if self.person.status == Person.Status.SUSPENDED_MEMBER:
                events = PersonEvent.get_events_list(self.person)
                state = PersonEvent.determine_state(events)

                if state["active_suspension_other"]:
                    PersonEvent.objects.create(
                        person=self.person,
                        date=self.date,
                        event=PersonEvent.Event.SUSPENSION_END,
                        is_auto=True,
                    )

        elif self.event == PersonEvent.Event.MEMBERSHIP_EXPULSED:
            PersonEvent.objects.create(
                person=self.person,
                date=self.date,
                event=PersonEvent.Event.MEMBERSHIP_END,
                is_auto=True,
            )

        elif self.event == PersonEvent.Event.SUPPORTER_END:
            if self.person.status == Person.Status.SUSPENDED_SUPPORTER:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.SUPPORTER_SUSPENSION_END,
                    is_auto=True,
                )

        elif self.event == PersonEvent.Event.DEATH:

            if self.person.status in [
                Person.Status.SUPPORTER,
                Person.Status.SUSPENDED_SUPPORTER,
            ]:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.SUPPORTER_END,
                    is_auto=True,
                )

            elif self.person.status in [
                Person.Status.MEMBER,
                Person.Status.SUSPENDED_MEMBER,
            ]:
                PersonEvent.objects.create(
                    person=self.person,
                    date=self.date,
                    event=PersonEvent.Event.MEMBERSHIP_END,
                    is_auto=True,
                )

    def _process_after_auto_events(self):
        """
        Vyhodnotí a vygeneruje automatické události na základě události.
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

        if adding:
            self._process_before_auto_events()

        super().save(*args, **kwargs)

        if adding:
            self._process_person_changes()
            self._process_after_auto_events()
            process_team_membership(self)
            send_person_event_notifications(self)
            process_email_account(self)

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
            "contact_by_koks": True,
            "contact_for_donations": True,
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
                state["contact_by_koks"] = False
                state["contact_for_donations"] = False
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
    PersonEvent.Event.SUPPORTER_REJECTED: {Person.Status.PERSON},
    PersonEvent.Event.SUPPORTER_END_UNVERIFIED: {
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
    },
    PersonEvent.Event.SUPPORTER_END: {
        Person.Status.SUPPORTER,
        Person.Status.SUSPENDED_SUPPORTER,
        Person.Status.DEAD,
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
    PersonEvent.Event.MEMBERSHIP_REJECTED: {
        Person.Status.PERSON,
        Person.Status.SUPPORTER,
    },
    PersonEvent.Event.MEMBERSHIP_END: {
        Person.Status.MEMBER,
        Person.Status.SUSPENDED_MEMBER,
        Person.Status.DEAD,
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
