import logging

from django.db import models
from simple_history.models import HistoricalRecords

from people.models import Person

from . import config

logger = logging.getLogger()


class Team(models.Model):
    """
    Model reprezentující Tým v organizační struktuře.
    """

    ROOT = config.ROOT
    REGION = config.REGION
    DISTRICT = config.DISTRICT

    LEVEL_CHOICES = (
        (ROOT, "celostátní"),
        (REGION, "krajská"),
        (DISTRICT, "místní"),
    )

    # typy na celostátní úrovni
    PARTY = config.PARTY
    CF = config.CF
    RP = config.RP
    RV = config.RV
    JRV = config.JRV
    KK = config.KK
    RK = config.RK
    DEPARTMENT = config.DEPARTMENT
    COMMISSION = config.COMMISSION
    VS = config.VS
    VV = config.VV
    TEAM = config.TEAM

    # typy na krajské úrovni
    KS = config.KS
    KF = config.KF
    PKS = config.PKS
    KS_REGP = config.KS_REGP
    KOKS = config.KOKS
    KS_DEPARTMENT = config.KS_DEPARTMENT
    KS_COMMISSION = config.KS_COMMISSION
    KS_VS = config.KS_VS
    KS_VV = config.KS_VV
    KS_VK = config.KS_VK
    KS_TEAM = config.KS_TEAM

    # typy na místní úrovni
    MS = config.MS
    MF = config.MF
    PMS = config.PMS
    MS_REGP = config.MS_REGP
    MS_VS = config.MS_VS
    MS_VV = config.MS_VV
    MS_VK = config.MS_VK
    MS_TEAM = config.MS_TEAM

    ROOT_TYPES = config.ROOT_TYPES
    REGION_TYPES = config.REGION_TYPES
    DISTRICT_TYPES = config.DISTRICT_TYPES

    TYPE_CHOICES = tuple((k, c.name) for k, c in config.TYPE_CONFIGS.items())

    parent = models.ForeignKey(
        "self",
        verbose_name="nadřazený tým",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
        related_query_name="child",
    )
    type = models.CharField(
        "typ", max_length=20, choices=TYPE_CHOICES, default=TEAM, db_index=True
    )
    level = models.CharField(
        "úroveň", max_length=10, choices=LEVEL_CHOICES, db_index=True
    )
    name = models.CharField("název", max_length=255)
    shortcut = models.CharField(
        "zkratka", max_length=20, unique=True, null=True, blank=True
    )
    people_db_id = models.IntegerField(
        "ID v databázi People", unique=True, null=True, blank=True
    )
    is_terminated = models.BooleanField("zrušený", default=False)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "tým"
        verbose_name_plural = "týmy"
        ordering = ("name",)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.level = self.type_config.level
        if self.type_config.is_singleton:
            if (
                Team.objects.filter(type=self.type, parent=self.parent)
                .exclude(id=self.id)
                .exists()
            ):
                raise ValueError(
                    f"Singleton Team type '{self.type}' of parent '{self.parent}' already exists."
                )
        super().save(*args, **kwargs)

    @property
    def type_config(self):
        return config.TYPE_CONFIGS[self.type]

    @property
    def available_roles(self):
        return self.type_config.roles or {}

    def full_name(self):
        if self.type == Team.MS:
            return f"{self.parent.name} – {self.name}"
        if self.type == Team.KS:
            return self.name
        raise NotImplementedError("Team.full_name works now only for type KS or MS.")


class TeamMembership(models.Model):
    MEMBER = config.MEMBER
    GUEST_MEMBER = config.GUEST_MEMBER
    HEAD = config.HEAD
    DEPUTY_1 = config.DEPUTY_1
    DEPUTY_2 = config.DEPUTY_2
    DEPUTY_3 = config.DEPUTY_3
    DEPUTY_4 = config.DEPUTY_4
    ASSISTANT = config.ASSISTANT
    CF_REPRESENTATIVE = config.CF_REPRESENTATIVE
    KF_REPRESENTATIVE = config.KF_REPRESENTATIVE

    # Musíme tady mít kompletní výčet možných rolí kvůli validaci modelu před
    # uložením. Omezení rolí dle typu týmu je ošetřeno v TeamMembershipAddInline
    ROLE_CHOICES = (
        (MEMBER, MEMBER),
        (GUEST_MEMBER, GUEST_MEMBER),
        (HEAD, HEAD),
        (DEPUTY_1, DEPUTY_1),
        (DEPUTY_2, DEPUTY_2),
        (DEPUTY_3, DEPUTY_3),
        (DEPUTY_4, DEPUTY_4),
        (ASSISTANT, ASSISTANT),
        (CF_REPRESENTATIVE, CF_REPRESENTATIVE),
        (KF_REPRESENTATIVE, KF_REPRESENTATIVE),
    )

    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.CASCADE)
    team = models.ForeignKey(Team, verbose_name="tým", on_delete=models.CASCADE)
    role = models.CharField("role", max_length=30, choices=ROLE_CHOICES, db_index=True)

    class Meta:
        verbose_name = "členství v týmu"
        verbose_name_plural = "členství v týmech"
        unique_together = (("person", "team", "role"),)

    def __str__(self):
        return f"TM {self.id}: {self.person} - {self.role} - {self.team}"

    def save(self, *args, **kwargs):
        if self.role not in self.team.available_roles:
            raise ValueError(
                f"Wrong role '{self.role}' for Team '{self.team}' of type '{self.team.type}'."
            )
        super().save(*args, **kwargs)
        self.process_auto_membership()

    def get_role_display(self):
        return self.team.available_roles[self.role]

    def process_auto_membership(self):
        # MF -> KF
        if self.team.type == Team.MF and self.role == TeamMembership.MEMBER:
            try:
                team = Team.objects.get(type=Team.KF, parent=self.team.parent.parent)
                TeamMembership.objects.get_or_create(
                    team=team, role=TeamMembership.MEMBER, person=self.person
                )
            except Team.DoesNotExist:
                logger.error("Missing KF for MF ID %s: %s", self.team.id, self.team)

        # KF -> CF
        if self.team.type == Team.KF and self.role == TeamMembership.MEMBER:
            try:
                team = Team.objects.get(type=Team.CF)
                TeamMembership.objects.get_or_create(
                    team=team, role=TeamMembership.MEMBER, person=self.person
                )
            except Team.DoesNotExist:
                logger.error("Missing CF!")

        # RV.CF_REPRESENTATIVE -> RV.MEMBER
        # RV.KF_REPRESENTATIVE -> RV.MEMBER
        if self.team.type == Team.RV and self.role in [
            TeamMembership.CF_REPRESENTATIVE,
            TeamMembership.KF_REPRESENTATIVE,
        ]:
            TeamMembership.objects.get_or_create(
                team=self.team, role=TeamMembership.MEMBER, person=self.person
            )

        # MS_REGP -> KS_REGP
        if self.team.type == Team.MS_REGP and self.role == TeamMembership.MEMBER:
            try:
                team = Team.objects.get(
                    type=Team.KS_REGP, parent=self.team.parent.parent
                )
                TeamMembership.objects.get_or_create(
                    team=team, role=TeamMembership.MEMBER, person=self.person
                )
            except Team.DoesNotExist:
                logger.error(
                    "Missing KS_REGP for MS_REGP ID %s: %s", self.team.id, self.team
                )
