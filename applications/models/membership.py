from datetime import datetime, timezone

from django.conf import settings
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from simple_history.models import HistoricalRecords

from octopus.utils import Color, ColoredStatusMixin
from organization.models import Team
from people.models import Person, PersonEvent
from shared.storage import protected_media_storage

from ..utils import ChangeLinkMixin, DeactivateReactivateMixin, application_scan_path
from .supporter import SupporterApplication

MEMBERSHIP_APPLICATION_OUTDATED = datetime(2021, 9, 18, tzinfo=timezone.utc)


class MembershipApplication(
    models.Model, ColoredStatusMixin, DeactivateReactivateMixin, ChangeLinkMixin
):
    """
    Źádost stát se členem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel`, `approve`,
    `confirm`, `reject`.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        APPROVED = "approved", "schválená"
        DONE = "done", "dokončená"
        REJECTED = "rejected", "zamítnutá"
        CANCELLED = "cancelled", "zrušená"
        INACTIVE = "inactive", "neaktivní"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.APPROVED: Color.BLUE,
        Status.DONE: Color.GREEN,
        Status.REJECTED: Color.RED,
        Status.CANCELLED: Color.GREY,
        Status.INACTIVE: Color.PURPLE,
    }

    STATUS_ORDER = {
        Status.NEW: 10,
        Status.APPROVED: 20,
        Status.INACTIVE: 30,
        Status.DONE: 40,
        Status.REJECTED: 50,
        Status.CANCELLED: 60,
    }

    status = models.CharField(
        "status",
        max_length=10,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    status_order = models.IntegerField("pořadí dle statusu", default=100)
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.PROTECT)
    team = models.ForeignKey(
        Team, verbose_name="oblastní sdružení", on_delete=models.PROTECT
    )
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="vytvořil*a",
        on_delete=models.PROTECT,
        related_name="created_membership_applications",
        related_query_name="created_membership_application",
    )

    is_approved = models.BooleanField("schválena", default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="zpracoval*a",
        on_delete=models.PROTECT,
        related_name="approved_membership_applications",
        related_query_name="approved_membership_application",
        null=True,
        blank=True,
    )
    acceptation_url = models.URLField(
        "odkaz na zápis či jednání o přijetí", max_length=255, null=True, blank=True
    )
    redmine_issue_url = models.URLField(
        "odkaz na podání v Redmine", max_length=255, null=True, blank=True
    )
    rejection_reason = models.TextField("odůvodnění zamítnutí", null=True, blank=True)

    is_confirmed = models.BooleanField("potvrzena", default=False)
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="potvrdil*a",
        on_delete=models.PROTECT,
        related_name="confirmed_membership_applications",
        related_query_name="donfirmed_membership_application",
        null=True,
        blank=True,
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "žádost stát se členem"
        verbose_name_plural = "žádosti stát se členy"
        ordering = ("status_order", "-created_at")
        permissions = [
            ("process_membership", "Může provést přijetí člena"),
            ("confirm_membership", "Může provést potvrzení přijetí člena"),
            ("deactivate_membershipapplication", "Může provést zneaktivnění žádosti"),
        ]

    def __str__(self):
        return f"Žádost stát se členem {self.person}"

    def save(self, *args, **kwargs):
        if self._state.adding is True:
            if "_using_correct_create" not in kwargs:
                raise RuntimeError(
                    "Nesahej na to ručně a použij SupporterApplication.create()"
                )
            else:
                del kwargs["_using_correct_create"]

        self.status_order = self.STATUS_ORDER[self.status]

        super().save(*args, **kwargs)

    @property
    def is_outdated(self):
        return self.created_at < MEMBERSHIP_APPLICATION_OUTDATED

    @classmethod
    def create(cls, person, user, note=None, **kwargs):
        """
        Vytvoří novou žádost stát se členem.
        """
        if person.status not in [Person.Status.PERSON, Person.Status.SUPPORTER]:
            raise ValueError(
                "Žádost stát se členem je omezena pouze na osoby se statusem 'osoba' nebo 'RegP'."
            )

        if cls.objects.filter(
            person=person,
            status__in=[
                MembershipApplication.Status.NEW,
                MembershipApplication.Status.INACTIVE,
                MembershipApplication.Status.APPROVED,
            ],
        ).exists():
            raise ValueError("Žádost stát se členem pro danou osobu již existuje.")

        # vytvoření žádosti
        application = cls(
            person=person, created_by=user, team=person.home_team, **kwargs
        )
        application._history_user = user
        application.save(_using_correct_create=True)

        # vytvoříme event
        event_note = application.team.full_name()
        if note:
            event_note += f" | {note}"

        PersonEvent.objects.create(
            person=person,
            set_by=user,
            date=application.created_at.date(),
            event=PersonEvent.Event.MEMBERSHIP_APPLIED,
            note=event_note,
            is_auto=False,
        )

        return application

    def cancel(self, user):
        """
        Zruší žádost stát se členem.
        """
        if self.status not in [
            MembershipApplication.Status.NEW,
            MembershipApplication.Status.INACTIVE,
        ]:
            raise ValueError("Zrušit lze pouze nová žádost.")

        self.status = MembershipApplication.Status.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user, acceptation_url):
        """
        Schválí žádost stát se členem.
        """
        if self.status != MembershipApplication.Status.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        self.status = MembershipApplication.Status.APPROVED
        self.acceptation_url = acceptation_url
        self.is_approved = True
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.MEMBERSHIP_ACCEPTED,
            is_auto=False,
            note=acceptation_url,
        )

        # storno případných žádostí stát se registrovaným příznivcem
        for application in self.person.supporterapplication_set.filter(
            status=SupporterApplication.Status.NEW
        ):
            application.cancel(user)

    def confirm(self, user):
        """
        Potvrdí žádost stát se členem.
        """
        if self.status != MembershipApplication.Status.APPROVED:
            raise ValueError("Potvrdit lze pouze schválená žádost.")

        self.status = MembershipApplication.Status.DONE
        self.is_confirmed = True
        self.confirmed_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.MEMBERSHIP_APPLICATION,
            is_auto=False,
        )

    def reject(self, user, decision_url, rejection_reason):
        """
        Zamítne žádost stát se členem.
        """
        if self.status != MembershipApplication.Status.NEW:
            raise ValueError("Zamítnout lze pouze nová žádost.")

        self.status = MembershipApplication.Status.REJECTED
        self.acceptation_url = decision_url
        self.rejection_reason = rejection_reason
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.MEMBERSHIP_REJECTED,
            is_auto=False,
            note=decision_url,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_membership"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_process_by_region(MembershipApplication):
            regions = user.get_active_regions()
            # porovnáváme self.team pro KS a self.team.region pro MS
            return self.team in regions or self.team.region in regions

        if gconfig.limit_process_by_region_only(MembershipApplication):
            return self.team in user.get_active_regions()

        if gconfig.limit_process_by_district(MembershipApplication):
            return self.team in user.get_active_districts()

        return True

    def can_confirm(self, user):
        """
        Může uživatel potvrdit tuto žádost?
        """
        return user.has_perm("applications.confirm_membership")

    def can_deactivate(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.deactivate_membershipapplication"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_deactivation_by_region(MembershipApplication):
            regions = user.get_active_regions()
            # porovnáváme self.team pro KS a self.team.region pro MS
            return self.team in regions or self.team.region in regions

        if gconfig.limit_deactivation_by_region_only(MembershipApplication):
            return self.team in user.get_active_regions()

        if gconfig.limit_deactivation_by_district(MembershipApplication):
            return self.team in user.get_active_districts()

        return True

    def can_be_approved(self):
        return self.status == MembershipApplication.Status.NEW

    def can_be_confirmed(self):
        if self.is_outdated:
            paper = PaperApplication.get_for_person(self.person)
            return (
                self.is_approved
                and paper
                and paper.status == PaperApplication.Status.VALID
            )
        return self.is_approved

    @property
    def is_printable(self):
        # staší žádosti nebyly vytvářeny přes formulář vyžadující všechna data,
        # a proto by se neměly přímo tisknout, byly by neúplné
        return self.person.past_political_membership is not None

    # pomocné funkce pro admin

    @admin.display(description="status", ordering="status_order")
    def colored_status(self):
        return super().colored_status()

    @admin.display(description="přihláška")
    def paper_application_status(self):
        if not self.is_outdated:
            return ""

        paper = PaperApplication.get_for_person(self.person)

        if paper and paper.status == PaperApplication.Status.NEW:
            return format_html(
                '<img src="/static/admin/img/icon-maybe.svg"> <a href="{}">nová</a>',
                reverse("admin:applications_paperapplication_change", args=[paper.id]),
            )

        if paper and paper.status == PaperApplication.Status.VALID:
            return format_html(
                '<img src="/static/admin/img/icon-yes.svg"> <a href="{}">platná</a>',
                reverse("admin:applications_paperapplication_change", args=[paper.id]),
            )

        return format_html(
            '<img src="/static/admin/img/icon-no.svg"> <a href="{}?person={}">nahrát</a>',
            reverse("admin:applications_paperapplication_add"),
            self.person.id,
        )

    def change_url(self):
        return reverse(
            "admin:applications_membershipapplication_change", args=(self.id,)
        )


class PaperApplication(models.Model, ColoredStatusMixin, ChangeLinkMixin):
    """
    Papírová přihláška člena.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        VALID = "valid", "platná"
        OUTDATED = "outdated", "vyřazená"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.VALID: Color.GREEN,
        Status.OUTDATED: Color.GREY,
    }

    status = models.CharField(
        "status",
        max_length=10,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.PROTECT)
    scan_file = models.FileField(
        "scan přihlášky",
        storage=protected_media_storage,
        upload_to=application_scan_path,
        null=True,
        blank=True,
    )
    is_in_archive = models.BooleanField("originál je v archivu", default=False)
    created_at = models.DateTimeField("přidána", auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Přihláška"
        verbose_name_plural = "Přihlášky"
        ordering = ("status", "-created_at")
        permissions = [
            (
                "view_archived_paper_applications",
                "Může vidět archivované scany přihlášek",
            )
        ]

    def __str__(self):
        return f"Přihláška {self.id} pro {self.person}"

    @classmethod
    def get_for_person(cls, person):
        return (
            cls.objects.filter(
                person=person,
                status__in=[PaperApplication.Status.NEW, PaperApplication.Status.VALID],
            )
            .order_by("created_at")
            .first()
        )

    def change_url(self):
        return reverse("admin:applications_paperapplication_change", args=(self.id,))

    @admin.display(description="scan v příloze", boolean=True)
    def has_scan(self):
        return bool(self.scan_file)
