import logging
from datetime import date

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from simple_history.models import HistoricalRecords

from notifications.process import send_payment_repeated_email
from octopus.utils import Color, ColoredStatusMixin
from organization.models import Team
from people.models import Person, PersonEvent

logger = logging.getLogger()


class Payment(models.Model, ColoredStatusMixin):
    """
    Model reprezentující platbu na účtu členských příspěvků.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        PAIRED = "paired", "spárovaná"
        REPEATED = "repeated", "opakovaná"
        INSUFFICIENT = "insufficient", "nedostatečná"
        RETURNED = "returned", "vrácená"
        OUTGOING = "outgoing", "odchozí"
        IGNORED = "ignored", "odloženo"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.PAIRED: Color.GREEN,
        Status.REPEATED: Color.BLUE,
        Status.INSUFFICIENT: Color.RED,
        Status.RETURNED: Color.PURPLE,
        Status.OUTGOING: Color.GREY,
        Status.IGNORED: Color.GREY,
    }

    EDITABLE_STATUSES = (
        Status.NEW,
        Status.REPEATED,
        Status.INSUFFICIENT,
        Status.RETURNED,
        Status.IGNORED,
    )

    status = models.CharField(
        "status",
        max_length=15,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    person = models.ForeignKey(
        Person, verbose_name="osoba", on_delete=models.PROTECT, null=True, blank=True
    )
    is_paired_automatically = models.BooleanField(
        "spárovaná automaticky", default=False
    )
    created_at = models.DateTimeField("importováno", auto_now_add=True)
    note = models.CharField("poznámka", max_length=255, blank=True, null=True)

    # info z API banky

    transaction_id = models.CharField(
        "ID transakce", max_length=20, db_index=True, unique=True
    )
    date = models.DateField("datum platby")
    amount = models.IntegerField("částka")
    currency = models.CharField("měna", max_length=3)
    account_number = models.CharField(
        "protiúčet", max_length=255, blank=True, null=True
    )
    account_number_full = models.CharField(
        "protiúčet", max_length=255, blank=True, null=True
    )
    account_name = models.CharField("název účtu", max_length=255, blank=True, null=True)
    bank_code = models.CharField("kód banky", max_length=10, blank=True, null=True)
    bank_name = models.CharField("název banky", max_length=255, blank=True, null=True)
    constant_symbol = models.CharField("KS", max_length=4, blank=True, null=True)
    variable_symbol = models.CharField("VS", max_length=10, blank=True, null=True)
    specific_symbol = models.CharField("SS", max_length=10, blank=True, null=True)
    user_identification = models.CharField(
        "uživatelská identifikace", max_length=255, blank=True, null=True
    )
    recipient_message = models.CharField(
        "zpráva pro příjemce", max_length=255, blank=True, null=True
    )
    type = models.CharField("typ operace", max_length=255, blank=True, null=True)
    executor = models.CharField("provedl", max_length=50, blank=True, null=True)
    comment = models.CharField("komentář", max_length=255, blank=True, null=True)
    instruction_id = models.CharField("ID pokynu", max_length=12, blank=True, null=True)
    specification = models.CharField("upřesnění", max_length=255, blank=True, null=True)
    bic = models.CharField("BIC", max_length=11, blank=True, null=True)
    reference = models.CharField(
        "reference plátce", max_length=255, blank=True, null=True
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "platba"
        verbose_name_plural = "platby"
        ordering = ("-date",)
        permissions = [("can_pair_payments", "Může párovat platby")]

    def __str__(self):
        return self.transaction_id

    def save(self, *args, **kwargs):
        if self._state.adding is True:
            if self.amount < 0:
                self.status = Payment.Status.OUTGOING
            elif self.amount < settings.PAYMENTS_MIN_AMOUNT:
                self.status = Payment.Status.INSUFFICIENT
        super().save(*args, **kwargs)

    def pair_with_person(self, person, *, user=None, auto=False):
        """
        Spáruje platbu s osobou
        """
        if self.status != Payment.Status.NEW:
            raise ValueError("Can pair only new payments.")

        # jedná se o první platbu?
        if person.last_payment is None:
            return self._finish_as_paired(person, user, auto)

        # jedná se o párování historické platby?
        if self.date < person.last_payment:
            return self._finish_as_historical(person, user, auto)

        # jedná se o opakovanou platbu?
        repeat_deadline = person.next_payment - relativedelta(
            months=12 - settings.PAYMENT_REPEATED_MONTHS
        )
        if self.date < repeat_deadline:
            return self._finish_as_repeated(person, user, auto)

        # jedná se o standardní očekávanou platbu
        return self._finish_as_paired(person, user, auto)

    def _finish_as_paired(self, person, user, auto):
        self.person = person
        self.status = Payment.Status.PAIRED
        self.is_paired_automatically = auto
        self.save()

        PersonEvent.objects.create(
            event=PersonEvent.Event.PAYMENT_RECEIVED,
            person=person,
            date=self.date,
            set_by=user,
            is_auto=auto,
            note=f"ID transakce: {self.transaction_id}",
        )

        person.last_payment = self.date
        person.next_payment = (person.next_payment or self.date) + relativedelta(
            years=1
        )
        person._change_reason = "změna datumů poslední a příští platby"
        person.save()

        today = date.today()

        PersonEvent.objects.create(
            event=PersonEvent.Event.PAYMENT_PAIRED,
            person=person,
            date=today,
            set_by=user,
            is_auto=auto,
            note=f"ID transakce: {self.transaction_id}",
        )

    def _finish_as_historical(self, person, user, auto):
        self.person = person
        self.status = Payment.Status.PAIRED
        self.is_paired_automatically = auto
        self.save()

        PersonEvent.objects.create(
            event=PersonEvent.Event.PAYMENT_RECEIVED,
            person=person,
            date=self.date,
            set_by=user,
            is_auto=auto,
            note=f"ID transakce: {self.transaction_id}",
        )

    def _finish_as_repeated(self, person, user, auto):
        self.person = person
        self.status = Payment.Status.REPEATED
        self.is_paired_automatically = auto
        self.save()

        send_payment_repeated_email(self.person, self)

    def find_person(self):
        """
        Najde osobu od které je platba
        """
        try:
            forum_id = int(self.variable_symbol)
        except Exception:
            logger.warning("Wrong VS in payment ID %s", self.id)
            return None

        try:
            return Person.objects.get(forum_id=forum_id)
        except Person.DoesNotExist:
            return None

    def try_auto_pair(self):
        """
        Pokusí se spárovat platbu s osobou
        """
        person = self.find_person()
        if person:
            self.pair_with_person(person, auto=True)
            return True
        return False

    # pomocné funkce pro admin

    @admin.display(description="částka")
    def amount_with_currency(self):
        return f"{self.amount} {self.currency}"

    @admin.display(description="status", ordering="status")
    def colored_status(self):
        return format_html(
            '<span style="color: #{};">{}</span>',
            self.STATUS_COLORS[self.status],
            self.get_status_display(),
        )


class TeamPaymentsSummaryProxy(Team):
    class Meta:
        proxy = True
        verbose_name = "přehled plateb"
        verbose_name_plural = "přehled plateb"
