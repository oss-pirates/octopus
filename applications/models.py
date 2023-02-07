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

from .utils import application_scan_path, generate_secret_key

MEMBERSHIP_APPLICATION_OUTDATED = datetime(2021, 9, 18, tzinfo=timezone.utc)


class DeactivateReactivateMixin:
    def deactivate(self, user):
        """
        Deaktivuje žádost.
        """
        if self.status != self.Status.NEW:
            raise ValueError("Deaktivovat lze pouze nová žádost.")

        self.status = self.Status.INACTIVE
        self._history_user = user
        self.save()

    def reactivate(self, user):
        """
        Reaktivuje žádost.
        """
        if self.status != self.Status.INACTIVE:
            raise ValueError("Reaktivovat lze pouze neaktivní žádost.")

        self.status = self.Status.NEW
        self._history_user = user
        self.save()


class VerificationApplication(
    models.Model, ColoredStatusMixin, DeactivateReactivateMixin
):
    """
    Žádost ověření totožnosti.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        APPROVED = "approved", "schválená"
        CANCELLED = "cancelled", "zrušená"
        INACTIVE = "inactive", "neaktivní"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.APPROVED: Color.GREEN,
        Status.CANCELLED: Color.GREY,
        Status.INACTIVE: Color.PURPLE,
    }

    status = models.CharField(
        "status",
        max_length=10,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.PROTECT)
    team = models.ForeignKey(
        Team, verbose_name="oblastní sdružení", on_delete=models.PROTECT
    )
    secret_key = models.IntegerField("ověřovací kód", default=generate_secret_key)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="vytvořil*a",
        on_delete=models.PROTECT,
        related_name="created_verifications",
        related_query_name="created_verification",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="ověřil*a",
        on_delete=models.PROTECT,
        related_name="approved_verifications",
        related_query_name="approved_verification",
        null=True,
        blank=True,
    )
    history = HistoricalRecords()

    class Meta:
        verbose_name = "žádost ověření totožnosti"
        verbose_name_plural = "žádosti ověření totožnosti"
        ordering = ("-status", "-created_at")
        permissions = [
            ("process_verification", "Může provést ověření totožnosti"),
            ("deactivate_verificationapplication", "Může provést zneaktivnění žádosti"),
        ]

    def __str__(self):
        return f"Žádost ověření totožnosti {self.person}"

    def save(self, *args, **kwargs):
        if self._state.adding is True:
            if "_using_correct_create" not in kwargs:
                raise RuntimeError(
                    "Nesahej na to ručně a použij VerificationApplication.create()"
                )
            else:
                del kwargs["_using_correct_create"]
        super().save(*args, **kwargs)

    @classmethod
    def create(cls, person, user, note=None):
        """
        Vytvoří novou žádost ověření totožnosti.
        """
        # storno starých žádostí
        if cls.objects.filter(
            person=person,
            status__in=[
                VerificationApplication.Status.NEW,
                VerificationApplication.Status.INACTIVE,
            ],
        ).exists():
            raise ValueError("Žádost ověření totožnosti pro danou osobu již existuje.")

        # vytvoření žádosti
        verification = cls(person=person, created_by=user, team=person.home_team)
        verification._history_user = user
        verification.save(_using_correct_create=True)

        # vytvoříme event
        event_note = verification.team.full_name()
        if note:
            event_note += f" | {note}"

        PersonEvent.objects.create(
            person=person,
            set_by=user,
            date=verification.created_at.date(),
            event=PersonEvent.Event.VERIFICATION_APPLIED,
            note=event_note,
            is_auto=False,
        )

        return verification

    def cancel(self, user):
        """
        Zruší žádost ověření totožnosti.
        """
        if self.status not in [
            VerificationApplication.Status.NEW,
            VerificationApplication.Status.INACTIVE,
        ]:
            raise ValueError("Zrušit lze pouze nová nebo neaktivní žádost.")

        self.status = VerificationApplication.Status.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user):
        """
        Schválí žádost ověření totožnosti.
        """
        if self.status != VerificationApplication.Status.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        if self.person == user.person:
            raise ValueError("Nelze ověřit sebe. Požádejte o ověření někoho jiného.")

        self.status = VerificationApplication.Status.APPROVED
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.VERIFICATION_DONE,
            is_auto=False,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_verification"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_process_by_region(VerificationApplication):
            regions = user.get_active_regions()
            # porovnáváme self.team pro KS a self.team.region pro MS
            return self.team in regions or self.team.region in regions

        if gconfig.limit_process_by_region_only(VerificationApplication):
            raise NotImplementedError("No use case. No tests.")
            # return self.team in user.get_active_regions()

        if gconfig.limit_process_by_district(VerificationApplication):
            raise NotImplementedError("No use case. No tests.")
            # return self.team in user.get_active_districts()

        return True

    def can_deactivate(self, user):
        """
        Může uživatel zneaktivnit žádost?
        """
        if not user.has_perm("applications.deactivate_verificationapplication"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_deactivation_by_region(VerificationApplication):
            regions = user.get_active_regions()
            # porovnáváme self.team pro KS a self.team.region pro MS
            return self.team in regions or self.team.region in regions

        if gconfig.limit_deactivation_by_region_only(VerificationApplication):
            raise NotImplementedError("No use case. No tests.")
            # return self.team in user.get_active_regions()

        if gconfig.limit_deactivation_by_district(VerificationApplication):
            raise NotImplementedError("No use case. No tests.")
            # return self.team in user.get_active_districts()

        return True

    @classmethod
    def get_active(cls, person):
        try:
            return cls.objects.get(
                status__in=[
                    VerificationApplication.Status.NEW,
                    VerificationApplication.Status.INACTIVE,
                ],
                person=person,
            )
        except cls.DoesNotExist:
            return None

    # pomocné funkce pro admin

    @admin.display(description="detail")
    def change_link(self):
        url = reverse(
            "admin:applications_verificationapplication_change", args=(self.id,)
        )
        return format_html('<a href="{}">detail</a>', url)


class SupporterApplication(models.Model, ColoredStatusMixin, DeactivateReactivateMixin):
    """
    Źádost stát se registrovaným příznivcem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        APPROVED = "approved", "schválená"
        CANCELLED = "cancelled", "zrušená"
        INACTIVE = "inactive", "neaktivní"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.APPROVED: Color.GREEN,
        Status.CANCELLED: Color.GREY,
        Status.INACTIVE: Color.PURPLE,
    }

    status = models.CharField(
        "status",
        max_length=10,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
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
        related_name="created_supporter_applications",
        related_query_name="created_supporter_application",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="schválil*a",
        on_delete=models.PROTECT,
        related_name="approved_supporter_applications",
        related_query_name="approved_supporter_application",
        null=True,
        blank=True,
    )
    history = HistoricalRecords()

    class Meta:
        verbose_name = "žádost registrace příznivce"
        verbose_name_plural = "žádosti registrace příznivců"
        ordering = ("-status", "-created_at")
        permissions = [
            ("process_supporter", "Může provést registraci příznivce"),
            ("deactivate_supporterapplication", "Může provést zneaktivnění žádosti"),
        ]

    def __str__(self):
        return f"Žádost registrace příznivce {self.person}"

    def save(self, *args, **kwargs):
        if self._state.adding is True:
            if "_using_correct_create" not in kwargs:
                raise RuntimeError(
                    "Nesahej na to ručně a použij SupporterApplication.create()"
                )
            else:
                del kwargs["_using_correct_create"]
        super().save(*args, **kwargs)

    @classmethod
    def create(cls, person, user, note=None):
        """
        Vytvoří novou žádost ověření totožnosti.
        """
        if person.status != Person.Status.PERSON:
            raise ValueError(
                "Žádost stát se RegP je omezena pouze na osoby se statusem 'osoba'."
            )

        if cls.objects.filter(
            person=person,
            status__in=[
                SupporterApplication.Status.NEW,
                SupporterApplication.Status.INACTIVE,
            ],
        ).exists():
            raise ValueError("Žádost stát se RegP pro danou osobu již existuje.")

        # vytvoření žádosti
        application = cls(person=person, created_by=user, team=person.home_team)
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
            event=PersonEvent.Event.SUPPORTER_APPLIED,
            note=event_note,
            is_auto=False,
        )

        return application

    def cancel(self, user):
        """
        Zruší žádost stát se RegP.
        """
        if self.status not in [
            SupporterApplication.Status.NEW,
            SupporterApplication.Status.INACTIVE,
        ]:
            raise ValueError("Zrušit lze pouze nová nebo neaktivní žádost.")

        self.status = SupporterApplication.Status.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user):
        """
        Schválí žádost stát se RegP.
        """
        if self.status != SupporterApplication.Status.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        self.status = SupporterApplication.Status.APPROVED
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.SUPPORTER_ACCEPTED,
            is_auto=False,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_supporter"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_process_by_region(SupporterApplication):
            raise NotImplementedError("No use case. No tests.")
            # regions = user.get_active_regions()
            # # porovnáváme self.team pro KS a self.team.region pro MS
            # return self.team in regions or self.team.region in regions

        if gconfig.limit_process_by_region_only(SupporterApplication):
            return self.team in user.get_active_regions()

        if gconfig.limit_process_by_district(SupporterApplication):
            return self.team in user.get_active_districts()

        return True

    def can_deactivate(self, user):
        """
        Může uživatel zneaktivnit žádost?
        """
        if not user.has_perm("applications.deactivate_supporterapplication"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_deactivation_by_region(SupporterApplication):
            regions = user.get_active_regions()
            # porovnáváme self.team pro KS a self.team.region pro MS
            return self.team in regions or self.team.region in regions

        if gconfig.limit_deactivation_by_region_only(SupporterApplication):
            return self.team in user.get_active_regions()

        if gconfig.limit_deactivation_by_district(SupporterApplication):
            return self.team in user.get_active_districts()

        return True

    # pomocné funkce pro admin

    @admin.display(description="detail")
    def change_link(self):
        url = reverse("admin:applications_supporterapplication_change", args=(self.id,))
        return format_html('<a href="{}">detail</a>', url)


class MembershipApplication(
    models.Model, ColoredStatusMixin, DeactivateReactivateMixin
):
    """
    Źádost stát se členem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        APPROVED = "approved", "schválená"
        DONE = "done", "dokončená"
        CANCELLED = "cancelled", "zrušená"
        INACTIVE = "inactive", "neaktivní"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.APPROVED: Color.BLUE,
        Status.DONE: Color.GREEN,
        Status.CANCELLED: Color.GREY,
        Status.INACTIVE: Color.PURPLE,
    }

    status = models.CharField(
        "status",
        max_length=10,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True,
    )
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
        verbose_name="schválil*a",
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
        ordering = ("-status", "-created_at")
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

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_membership"):
            return False

        gconfig = user.get_active_group_config()

        if gconfig.limit_process_by_region(MembershipApplication):
            raise NotImplementedError("No use case. No tests.")
            # regions = user.get_active_regions()
            # # porovnáváme self.team pro KS a self.team.region pro MS
            # return self.team in regions or self.team.region in regions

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

    @admin.display(description="detail")
    def change_link(self):
        url = reverse(
            "admin:applications_membershipapplication_change", args=(self.id,)
        )
        return format_html('<a href="{}">detail</a>', url)


class PaperApplication(models.Model, ColoredStatusMixin):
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

    # pomocné funkce pro admin

    @admin.display(description="detail")
    def change_link(self):
        url = reverse("admin:applications_paperapplication_change", args=(self.id,))
        return format_html('<a href="{}">detail</a>', url)

    @admin.display(description="scan v příloze", boolean=True)
    def has_scan(self):
        return bool(self.scan_file)
