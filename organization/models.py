import logging

from django.conf import settings
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from django.utils.text import slugify
from simple_history.models import HistoricalRecords

from octopus.utils import bool_icon_alt

from . import config
from .managers import TeamMembershipQuerySet, TeamQuerySet

logger = logging.getLogger()


class Team(models.Model):
    """
    Model reprezentující Tým v organizační struktuře.

    Koukni na pomocné objects Manager metody v managers.TeamQuerySet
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
    REGP = config.REGP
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
    type = models.CharField("typ", max_length=20, choices=TYPE_CHOICES, db_index=True)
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
    forum_id = models.IntegerField(
        "ID v databázi fóra", unique=True, null=True, blank=True
    )
    is_terminated = models.BooleanField("zrušený", default=False)
    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )
    is_managed_manually = models.BooleanField("ručně spravovaný", default=False)
    history = HistoricalRecords()

    objects = TeamQuerySet.as_manager()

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

        if self.parent and self.parent.type not in config.VALID_PARENT_TYPES[self.type]:
            raise ValueError(
                f"Wrong parent Team type '{self.parent.type}' for child type '{self.type}'."
            )

        super().save(*args, **kwargs)

    @property
    def type_config(self):
        return config.TYPE_CONFIGS[self.type]

    @property
    def available_roles(self):
        return self.type_config.roles or {}

    @property
    def has_editable_members(self):
        return bool(self.available_roles and not self.type_config.auto_members)

    def full_name(self):
        if self.type == Team.MS:
            return f"{self.parent.name} – {self.name}"
        if self.type == Team.KS:
            return self.name
        raise NotImplementedError("Team.full_name works now only for type KS or MS.")

    @property
    def group_email(self):
        if self.type in [Team.PKS, Team.PMS]:
            slug = slugify(self.name).replace("-", "")[3:]
            return f"{slug}@{settings.EMAIL_DOMAIN}"
        raise NotImplementedError("Team.group_email works only for type PKS or PMS.")

    def members_emails(self):
        tms = self.teammembership_set.filter(is_suspended=False).prefetch_related(
            "person"
        )
        return {tm.person.first_available_email for tm in tms}

    # pomocné funkce pro admin

    @admin.display(description="název")
    def change_link(self):
        url = reverse("admin:organization_team_change", args=(self.id,))
        return format_html('<a href="{}">{}</a>', url, self.name)

    @admin.display(description="nadřazený tým")
    def parent_link(self):
        if self.parent:
            url = reverse("admin:organization_team_change", args=(self.parent.id,))
            return format_html('<a href="{}">{}</a>', url, self.parent.name)
        return "-"

    @admin.display(description="zrušený", ordering="is_terminated")
    def is_terminated_alt(self):
        return bool_icon_alt(self.is_terminated)

    @admin.display(description="ručně spravovaný", ordering="is_managed_manually")
    def is_managed_manually_alt(self):
        return bool_icon_alt(self.is_managed_manually)


class TeamMembership(models.Model):
    """
    Model vazby členství osoby v Týmu.

    Koukni na pomocné objects Manager metody v managers.TeamMembershipQuerySet
    """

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

    person = models.ForeignKey(
        "people.Person", verbose_name="osoba", on_delete=models.CASCADE
    )
    team = models.ForeignKey(Team, verbose_name="tým", on_delete=models.CASCADE)
    role = models.CharField("role", max_length=30, choices=ROLE_CHOICES, db_index=True)
    is_suspended = models.BooleanField("pozastaveno", default=False)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    started_at = models.DateField("začátek", null=True, blank=True)
    ended_at = models.DateField("konec", null=True, blank=True)
    expected_end_at = models.DateField("očekávaný konec", null=True, blank=True)
    note = models.CharField("poznámka", max_length=255, null=True, blank=True)

    objects = TeamMembershipQuerySet.as_manager()

    class Meta:
        verbose_name = "členství v týmu"
        verbose_name_plural = "členství v týmech"
        unique_together = (("person", "team", "role"),)

    def __str__(self):
        return f"TM {self.id}: {self.person} - {self.get_role_display()} - {self.team}"

    def save(self, *args, **kwargs):
        if self.role not in self.team.available_roles:
            raise ValueError(
                f"Wrong role '{self.role}' for Team '{self.team}' of type '{self.team.type}'."
            )
        if self.started_at and self.ended_at and self.started_at > self.ended_at:
            raise ValueError(
                f"Start date '{self.started_at}' bigger than end date '{self.ended_at}'."
            )
        super().save(*args, **kwargs)
        self.process_auto_membership()

    @admin.display(description="role", ordering="role")
    def get_role_display(self):
        return self.team.available_roles[self.role]

    def process_auto_membership(self):
        # RV.CF_REPRESENTATIVE -> RV.MEMBER
        # RV.KF_REPRESENTATIVE -> RV.MEMBER
        if self.team.type == Team.RV and self.role in [
            TeamMembership.CF_REPRESENTATIVE,
            TeamMembership.KF_REPRESENTATIVE,
        ]:
            TeamMembership.objects.get_or_create(
                team=self.team, role=TeamMembership.MEMBER, person=self.person
            )

    @classmethod
    def sort_members(cls, members):
        roles = [choice[0] for choice in cls.ROLE_CHOICES]
        return sorted(members, key=lambda member: roles.index(member.role))

    # pomocné funkce pro admin

    @admin.display(description="pozastaveno", ordering="is_suspended")
    def is_suspended_alt(self):
        if self.team.type_config.suspendable:
            return bool_icon_alt(self.is_suspended)
        return ""
