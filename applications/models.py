from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from simple_history.models import HistoricalRecords

from organization.models import Team
from people.models import Person, PersonEvent

from .utils import application_scan_path, generate_secret_key


class VerificationApplication(models.Model):
    """
    Žádost o ověření.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    NEW = "new"
    APPROVED = "approved"
    CANCELLED = "cancelled"

    STATUS_CHOICES = (
        (NEW, "nová"),
        (APPROVED, "schválená"),
        (CANCELLED, "zrušená"),
    )

    status = models.CharField(
        "status", max_length=10, choices=STATUS_CHOICES, default=NEW, db_index=True
    )
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.PROTECT)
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
        verbose_name = "žádost o ověření"
        verbose_name_plural = "žádosti o ověření"
        ordering = ("-status", "-created_at")
        permissions = [("process_verification", "Může provést ověření totožnosti")]

    def __str__(self):
        return f"Žádost o ověření {self.person}"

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
        Vytvoří novou žádost o ověření.
        """
        # storno starých žádostí
        for old in cls.objects.filter(
            person=person, status=VerificationApplication.NEW
        ):
            old.status = VerificationApplication.CANCELLED
            old._history_user = user
            old._change_reason = "Vytvoření nové žádosti."
            old.save()

        # vytvoření žádosti
        verification = cls(person=person, created_by=user)
        verification._history_user = user
        verification.save(_using_correct_create=True)

        # vytvoříme event
        PersonEvent.objects.create(
            person=person,
            set_by=user,
            date=verification.created_at.date(),
            event=PersonEvent.VERIFICATION_APPLIED,
            note=note,
            is_auto=False,
        )

        return verification

    def cancel(self, user):
        """
        Zruší žádost o ověření.
        """
        if self.status != VerificationApplication.NEW:
            raise ValueError("Zrušit lze pouze nová žádost.")

        self.status = VerificationApplication.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user):
        """
        Schválí žádost o ověření.
        """
        if self.status != VerificationApplication.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        if self.person == user.person:
            raise ValueError("Nelze ověřit sebe. Požádejte o ověření někoho jiného.")

        self.status = VerificationApplication.APPROVED
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.VERIFICATION_DONE,
            is_auto=False,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_verification"):
            return False

        config = user.get_active_group_config()

        if config.limit_by_region:
            return self.person.region in config.get_user_regions(user)

        if config.limit_by_district:
            # pro limit_by_district omezujeme dle regionu, protože PMS může
            # ověřovat identitu pro celý kraj
            regions = [t.parent for t in config.get_user_districts(user)]
            return self.person.region in regions

        return True


class SupporterApplication(models.Model):
    """
    Źádost stát se registrovaným příznivcem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    NEW = "new"
    APPROVED = "approved"
    CANCELLED = "cancelled"

    STATUS_CHOICES = (
        (NEW, "nová"),
        (APPROVED, "schválená"),
        (CANCELLED, "zrušená"),
    )

    status = models.CharField(
        "status", max_length=10, choices=STATUS_CHOICES, default=NEW, db_index=True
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
        permissions = [("process_supporter", "Může provést registraci příznivce")]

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
    def create(cls, person, team, user, note=None):
        """
        Vytvoří novou žádost o ověření.
        """
        if person.status != Person.PERSON:
            raise ValueError(
                "Žádost stát se RegP je omezena pouze na osoby se statusem 'osoba'."
            )

        if cls.objects.filter(person=person, status=SupporterApplication.NEW).exists():
            raise ValueError("Žádost stát se RegP pro danou osobu již existuje.")

        if team.type not in (Team.KS, Team.MS):
            raise ValueError("Do žádosti stát se RegP se uvádí KS nebo MS.")

        # vytvoření žádosti
        application = cls(person=person, created_by=user, team=team)
        application._history_user = user
        application.save(_using_correct_create=True)

        # vytvoříme event
        PersonEvent.objects.create(
            person=person,
            set_by=user,
            date=application.created_at.date(),
            event=PersonEvent.SUPPORTER_APPLIED,
            note=note,
            is_auto=False,
        )

        return application

    def cancel(self, user):
        """
        Zruší žádost stát se RegP.
        """
        if self.status != SupporterApplication.NEW:
            raise ValueError("Zrušit lze pouze nová žádost.")

        self.status = SupporterApplication.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user):
        """
        Schválí žádost stát se RegP.
        """
        if self.status != SupporterApplication.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        self.status = SupporterApplication.APPROVED
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.SUPPORTER_ACCEPTED,
            is_auto=False,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_supporter"):
            return False

        config = user.get_active_group_config()

        if config.limit_by_region:
            return self.team in config.get_user_regions(user)

        if config.limit_by_district:
            return self.team in config.get_user_districts(user)

        return True

    def full_team_name(self):
        if self.team.type == Team.MS:
            return f"{self.team.parent} - {self.team}"
        return f"{self.team}"


class MembershipApplication(models.Model):
    """
    Źádost stát se členem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    NEW = "new"
    APPROVED = "approved"
    CANCELLED = "cancelled"

    STATUS_CHOICES = (
        (NEW, "nová"),
        (APPROVED, "schválená"),
        (CANCELLED, "zrušená"),
    )

    status = models.CharField(
        "status", max_length=10, choices=STATUS_CHOICES, default=NEW, db_index=True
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
    history = HistoricalRecords()

    class Meta:
        verbose_name = "žádost stát se členem"
        verbose_name_plural = "žádosti stát se členy"
        ordering = ("-status", "-created_at")
        permissions = [("process_membership", "Může provést přijetí člena")]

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

    @classmethod
    def create(cls, person, team, user, note=None):
        """
        Vytvoří novou žádost stát se členem.
        """
        if person.status not in [Person.PERSON, Person.SUPPORTER]:
            raise ValueError(
                "Žádost stát se členem je omezena pouze na osoby se statusem 'osoba' nebo 'RegP'."
            )

        if cls.objects.filter(person=person, status=MembershipApplication.NEW).exists():
            raise ValueError("Žádost stát se členem pro danou osobu již existuje.")

        if team.type not in (Team.KS, Team.MS):
            raise ValueError("Do žádosti stát se členem se uvádí KS nebo MS.")

        # vytvoření žádosti
        application = cls(person=person, created_by=user, team=team)
        application._history_user = user
        application.save(_using_correct_create=True)

        # vytvoříme event
        PersonEvent.objects.create(
            person=person,
            set_by=user,
            date=application.created_at.date(),
            event=PersonEvent.MEMBERSHIP_APPLIED,
            note=note,
            is_auto=False,
        )

        return application

    def cancel(self, user):
        """
        Zruší žádost stát se členem.
        """
        if self.status != MembershipApplication.NEW:
            raise ValueError("Zrušit lze pouze nová žádost.")

        self.status = MembershipApplication.CANCELLED
        self._history_user = user
        self.save()

    def approve(self, user, acceptation_url):
        """
        Schválí žádost stát se členem.
        """
        if self.status != MembershipApplication.NEW:
            raise ValueError("Schválit lze pouze nová žádost.")

        self.status = MembershipApplication.APPROVED
        self.acceptation_url = acceptation_url
        self.approved_by = user
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.MEMBERSHIP_ACCEPTED,
            is_auto=False,
            note=acceptation_url,
        )

    def can_process(self, user):
        """
        Může uživatel zpracovat tuto žádost?
        """
        if not user.has_perm("applications.process_membership"):
            return False

        config = user.get_active_group_config()

        if config.limit_by_region:
            return self.team in config.get_user_regions(user)

        if config.limit_by_district:
            return self.team in config.get_user_districts(user)

        return True

    def full_team_name(self):
        if self.team.type == Team.MS:
            return f"{self.team.parent} - {self.team}"
        return f"{self.team}"

    def paper_application_status(self):
        paper = PaperApplication.get_for_person(self.person)

        if paper and paper.status == PaperApplication.NEW:
            return format_html(
                '<img src="/static/admin/img/icon-maybe.svg"> <a href="{}">nová</a>',
                reverse("admin:applications_paperapplication_change", args=[paper.id]),
            )

        if paper and paper.status == PaperApplication.VALID:
            return format_html(
                '<img src="/static/admin/img/icon-yes.svg"> <a href="{}">platná</a>',
                reverse("admin:applications_paperapplication_change", args=[paper.id]),
            )

        return format_html(
            '<img src="/static/admin/img/icon-no.svg"> <a href="{}?person={}">nahrát</a>',
            reverse("admin:applications_paperapplication_add"),
            self.person.id,
        )

    paper_application_status.short_description = "přihláška"


class PaperApplication(models.Model):
    """
    Papírová přihláška člena.
    """

    NEW = "new"
    VALID = "valid"
    OUTDATED = "outdated"

    STATUS_CHOICES = (
        (NEW, "nová"),
        (VALID, "platná"),
        (OUTDATED, "vyřazená"),
    )

    status = models.CharField(
        "status", max_length=10, choices=STATUS_CHOICES, default=NEW, db_index=True
    )
    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.PROTECT)
    scan_file = models.FileField(
        "scan přihlášky", upload_to=application_scan_path, null=True, blank=True
    )
    is_in_archive = models.BooleanField("originál je v archivu", default=False)
    created_at = models.DateTimeField("přidána", auto_now_add=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Přihláška"
        verbose_name_plural = "Přihlášky"
        ordering = ("status", "-created_at")

    def __str__(self):
        return f"Přihláška {self.id} pro {self.person}"

    @classmethod
    def get_for_person(cls, person):
        return (
            cls.objects.filter(
                person=person,
                status__in=[PaperApplication.NEW, PaperApplication.VALID],
            )
            .order_by("created_at")
            .first()
        )

    def has_scan(self):
        return bool(self.scan_file)

    has_scan.short_description = "scan v příloze"
    has_scan.boolean = True
