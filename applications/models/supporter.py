from django.conf import settings
from django.contrib import admin
from django.db import models
from django.urls import reverse
from simple_history.models import HistoricalRecords

from octopus.utils import Color, ColoredStatusMixin
from organization.models import Team
from people.models import Person, PersonEvent

from ..utils import ChangeLinkMixin, DeactivateReactivateMixin


class SupporterApplication(
    models.Model, ColoredStatusMixin, DeactivateReactivateMixin, ChangeLinkMixin
):
    """
    Źádost stát se registrovaným příznivcem.

    Nehraj si s modelem přímo, ale použij metody `create`, `cancel` a `approve`.
    """

    class Status(models.TextChoices):
        NEW = "new", "nová"
        APPROVED = "approved", "schválená"
        REJECTED = "rejected", "zamítnutá"
        CANCELLED = "cancelled", "zrušená"
        INACTIVE = "inactive", "neaktivní"

    STATUS_COLORS = {
        Status.NEW: Color.ORANGE,
        Status.APPROVED: Color.GREEN,
        Status.REJECTED: Color.RED,
        Status.CANCELLED: Color.GREY,
        Status.INACTIVE: Color.PURPLE,
    }

    STATUS_ORDER = {
        Status.NEW: 10,
        Status.INACTIVE: 20,
        Status.APPROVED: 30,
        Status.REJECTED: 40,
        Status.CANCELLED: 50,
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
        related_name="created_supporter_applications",
        related_query_name="created_supporter_application",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="zpracoval*a",
        on_delete=models.PROTECT,
        related_name="approved_supporter_applications",
        related_query_name="approved_supporter_application",
        null=True,
        blank=True,
    )
    rejection_reason = models.TextField("odůvodnění zamítnutí", null=True, blank=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "žádost registrace příznivce"
        verbose_name_plural = "žádosti registrace příznivců"
        ordering = ("status_order", "-created_at")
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

        self.status_order = self.STATUS_ORDER[self.status]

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

    def reject(self, user, rejection_reason):
        """
        Zamítne žádost stát se RegP.
        """
        if self.status != SupporterApplication.Status.NEW:
            raise ValueError("Zamítnout lze pouze nová žádost.")

        self.status = SupporterApplication.Status.REJECTED
        self.approved_by = user
        self.rejection_reason = rejection_reason
        self._history_user = user
        self.save()

        # vytvoříme event
        PersonEvent.objects.create(
            person=self.person,
            set_by=user,
            date=self.changed_at.date(),
            event=PersonEvent.Event.SUPPORTER_REJECTED,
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

    def change_url(self):
        return reverse(
            "admin:applications_supporterapplication_change", args=(self.id,)
        )

    # pomocné funkce pro admin

    @admin.display(description="status", ordering="status_order")
    def colored_status(self):
        return super().colored_status()
