from django.conf import settings
from django.db import models
from django.urls import reverse
from simple_history.models import HistoricalRecords

from octopus.utils import Color, ColoredStatusMixin
from organization.models import Team
from people.models import Person, PersonEvent

from ..utils import ChangeLinkMixin, DeactivateReactivateMixin, generate_secret_key


class VerificationApplication(
    models.Model, ColoredStatusMixin, DeactivateReactivateMixin, ChangeLinkMixin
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

    def change_url(self):
        return reverse(
            "admin:applications_verificationapplication_change", args=(self.id,)
        )
