import logging
from datetime import date
from functools import reduce
from operator import or_

from django.conf import settings
from django.contrib import admin
from django.db import models
from django.urls import reverse
from django.utils.html import format_html
from django.utils.text import slugify
from simple_history.models import HistoricalRecords
from tree_queries.models import TreeNode, TreeNodeForeignKey

from octopus.utils import bool_icon_alt

from . import config
from .config import MembershipCondition
from .managers import TeamMembershipQuerySet, TeamQuerySet

logger = logging.getLogger()


class Team(TreeNode):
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
    CEN = config.CEN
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

    parent = TreeNodeForeignKey(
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
    shortcut_part = models.CharField(
        "specifická část zkratky", max_length=20, null=True, blank=True
    )
    people_db_id = models.IntegerField(
        "ID v databázi People", unique=True, null=True, blank=True
    )
    is_terminated = models.BooleanField("zrušený", default=False)
    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )
    is_managed_manually = models.BooleanField("ručně spravovaný", default=False)
    # denormalizované KS a MS pro efektivní filtrování
    region = models.ForeignKey(
        "self",
        verbose_name="krajské sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    district = models.ForeignKey(
        "self",
        verbose_name="místní sdružení",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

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

        if self.parent:
            # team is not saved yet so we can't use ancestors() directly
            self.region = (
                self.parent.ancestors(include_self=True).filter(type=Team.KS).first()
            )
            self.district = (
                self.parent.ancestors(include_self=True).filter(type=Team.MS).first()
            )

        if self.type_config.shortcut_part:
            self.shortcut_part = self.type_config.shortcut_part

        if self.shortcut_part:
            self.shortcut = self.make_shortcut()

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
            return f"{self.region.name} – {self.name}"
        if self.type == Team.KS:
            return self.name
        raise NotImplementedError("Team.full_name works now only for type KS or MS.")

    def make_shortcut(self):
        parts = []

        if self.level == Team.REGION and self.type != Team.KS and self.region:
            parts.append(self.region.shortcut_part)

        elif self.type == Team.MS and self.region:
            parts.append(self.region.shortcut_part)

        elif self.level == Team.DISTRICT and self.type != Team.MS:
            if self.region:
                parts.append(self.region.shortcut_part)
            if self.district:
                parts.append(self.district.shortcut_part)

        parts.append(self.shortcut_part)
        return "-".join(parts)

    @property
    def group_email(self):
        if self.type in [Team.PKS, Team.PMS]:
            slug = slugify(self.name).replace("-", "")[3:]
            return f"{slug}@{settings.EMAIL_DOMAIN}"
        raise NotImplementedError("Team.group_email works only for type PKS or PMS.")

    def members_emails(self):
        tms = (
            self.teammembership_set.active().not_suspended().prefetch_related("person")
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

    ROLE_CHOICES = (
        (HEAD, HEAD),
        (DEPUTY_1, DEPUTY_1),
        (DEPUTY_2, DEPUTY_2),
        (DEPUTY_3, DEPUTY_3),
        (DEPUTY_4, DEPUTY_4),
        (MEMBER, MEMBER),
        (GUEST_MEMBER, GUEST_MEMBER),
        (CF_REPRESENTATIVE, CF_REPRESENTATIVE),
        (KF_REPRESENTATIVE, KF_REPRESENTATIVE),
        (ASSISTANT, ASSISTANT),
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
    note = models.TextField("poznámka", null=True, blank=True)
    role_order = models.IntegerField("pořadí dle role")
    started_url = models.URLField("odkaz na začátek", null=True, blank=True)

    objects = TeamMembershipQuerySet.as_manager()

    class Meta:
        verbose_name = "členství v týmu"
        verbose_name_plural = "členství v týmech"
        unique_together = (
            ("person", "team", "role", "started_at"),
            ("person", "team", "role", "ended_at"),
        )
        ordering = ("role_order",)

    def __str__(self):
        return f"{self.person} ~~ {self.get_role_display()} ~~ {self.team}"

    def save(self, *args, **kwargs):
        if self.role not in self.team.available_roles:
            raise ValueError(
                f"Wrong role '{self.role}' for Team '{self.team}' of type '{self.team.type}'."
            )

        if self.started_at and self.ended_at and self.started_at > self.ended_at:
            raise ValueError(
                f"Start date '{self.started_at}' bigger than end date '{self.ended_at}'."
            )

        self.role_order = [ch[0] for ch in TeamMembership.ROLE_CHOICES].index(self.role)

        super().save(*args, **kwargs)

        self.create_auto_groups()
        self.update_auto_group_memberships()

        # reset user groups for roles and persmissions
        user = self.person.get_user()
        if user:
            from users.utils import reset_user_auth_groups  # circular import

            reset_user_auth_groups(user)

    @admin.display(description="role", ordering="role")
    def get_role_display(self):
        return self.team.available_roles[self.role]

    @admin.display(description="aktivní", boolean=True)
    def is_active(self):
        when = date.today()
        return (self.started_at is None or self.started_at <= when) and (
            self.ended_at is None or self.ended_at >= when
        )

    # pomocné funkce pro admin

    @admin.display(description="pozastaveno", ordering="is_suspended")
    def is_suspended_alt(self):
        if self.team.type_config.suspendable:
            return bool_icon_alt(self.is_suspended)
        return ""

    @classmethod
    def has_collision(cls, team, person, role, started_at, ended_at, exclude_id=None):
        """
        Vrací True pokud existuje kolize s existujícím členstvím v týmu pro
        zadané parametry.
        """
        qs = cls.objects.filter(team=team, person=person, role=role)
        if exclude_id is not None:
            qs = qs.exclude(id=exclude_id)

        if started_at is not None:
            if qs.active(started_at).exists():
                return True

        if ended_at is not None:
            if qs.active(ended_at).exists():
                return True

        if started_at is None and ended_at is None:
            if qs.exists():
                return True

        if started_at is None and ended_at is not None:
            if qs.filter(started_at__lte=ended_at).exists():
                return True

        if ended_at is None and started_at is not None:
            if qs.filter(ended_at__gte=started_at).exists():
                return True

        if ended_at is not None and started_at is not None:
            if qs.filter(started_at__gte=started_at, ended_at__lte=ended_at).exists():
                return True

        return False

    def membership_condition(self):
        if self.team.type_config.suspendable:
            return MembershipCondition(
                type=self.team.type, role=self.role, is_suspended=self.is_suspended
            )
        return MembershipCondition(type=self.team.type, role=self.role)

    def create_auto_groups(self):
        result = []
        condition = self.membership_condition()
        for group_config in config.AUTO_GROUP_CONFIGS.values():

            # if group has conditional roles for creating, we don't create it
            # when just bound roles match
            if group_config.create_when_roles:
                group_roles = group_config.create_when_roles
            else:
                group_roles = group_config.bound_roles

            for group_role in group_roles:
                if condition == group_role:
                    try:
                        team = self.team.ancestors(include_self=True).get(
                            type=group_config.team_type
                        )
                    except Team.DoesNotExist:
                        team = Team.objects.get(
                            parent=self.team.parent, type=group_config.team_type
                        )
                    group, created = Group.get_or_create(group_config, team)
                    result.append((group, created))
        return result

    def update_auto_group_memberships(self):
        if self.is_active():
            condition = self.membership_condition()

            # delete group memberships which doesn't match condition anymore
            for gm in self.groupmembership_set.all().select_related("group"):
                for group_role in gm.group.config.bound_roles:
                    if condition == group_role:
                        break
                else:
                    gm.delete()

            # create new group memberships
            team_ancestors = self.team.ancestors(include_self=True).only("id", "type")
            for group_config in config.AUTO_GROUP_CONFIGS.values():
                for group_role in group_config.bound_roles:
                    if condition == group_role:

                        team = team_ancestors.get(type=group_config.team_type)

                        try:
                            group = Group.objects.only("id").get(
                                config_key=group_config.key, team=team
                            )
                        except Group.DoesNotExist:
                            continue

                        GroupMembership.objects.only("id").get_or_create(
                            person_id=self.person_id,
                            group_id=group.id,
                            is_auto=True,
                            defaults={"team_membership_id": self.id},
                        )

        else:
            for gm in self.groupmembership_set.all():
                gm.delete()

            # there may be team memberships with colliding group membership
            # condition, so trigger update
            for tm in self.person.teammembership_set.active():
                tm.update_auto_group_memberships()


# Tohle se bude plést s django.contrib.auth.models.Group Ale prostě není dobrá
# alternativa. (Klidně tohle použijte jako epitaf na můj hrob.)
class Group(models.Model):
    """
    Model reprezentující Skupinu v organizační struktuře.
    """

    AUTO = config.AUTO
    SEMIAUTO = config.SEMIAUTO
    MANUAL = config.MANUAL

    MANAGEMENT_CHOICES = (
        (AUTO, "automatická"),
        (SEMIAUTO, "kombinovaná"),
        (MANUAL, "manuální"),
    )

    config_key = models.CharField(
        "identifikátor konfigurace", max_length=50, null=True, blank=True
    )
    management = models.CharField(
        "správa", max_length=10, choices=MANAGEMENT_CHOICES, db_index=True
    )
    name = models.CharField("název", unique=True, max_length=255)
    shortcut = models.CharField(
        "zkratka", max_length=50, unique=True, null=True, blank=True
    )
    team = models.ForeignKey(
        Team, verbose_name="pro tým", on_delete=models.PROTECT, null=True, blank=True
    )
    forum_id = models.IntegerField("ID ve fóru", unique=True, null=True, blank=True)
    sync_to_forum = models.BooleanField("sync s fórem", default=False)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "skupina"
        verbose_name_plural = "skupiny"
        ordering = ("name",)

    def __str__(self):
        return self.name

    @classmethod
    def get_or_create(cls, config, team):
        if team.type != config.team_type:
            raise ValueError(
                f"Wrong team type '{team.type}' for group config expecting '{config.team_type}'."
            )

        try:
            group = cls.objects.get(config_key=config.key, team=team)
            created = False
        except cls.DoesNotExist:
            group = cls.objects.create(
                config_key=config.key,
                team=team,
                management=config.management,
                shortcut=cls.make_shortcut(config, team),
                name=config.name_format.format(team_name=team.name),
            )
            created = True

        if created:
            group.update_auto_memberships()

        return group, created

    @staticmethod
    def make_shortcut(config, team):
        parts = []

        if team.level == Team.REGION:
            if team.type == Team.KS:
                parts.append(team.shortcut)
            else:
                parts.append(team.region.shortcut)
                parts.append(team.shortcut_part)

        if team.level == Team.DISTRICT:
            if team.type == Team.MS:
                parts.append(team.shortcut)
            else:
                parts.append(team.district.shortcut)
                parts.append(team.shortcut_part)

        if team.level == Team.ROOT:
            ancestor = team.parent
            while ancestor:
                if ancestor.type == Team.CEN:
                    parts.append(ancestor.shortcut)
                    break
                if ancestor.type == Team.PARTY:
                    parts.append(ancestor.shortcut)
                    break
                ancestor = ancestor.parent
            parts.append(team.shortcut_part)

        if config.shortcut_part:
            parts.append(config.shortcut_part)

        return "_".join(parts).lower()

    def update_auto_memberships(self):
        auto_config = config.AUTO_GROUP_CONFIGS[self.config_key]

        if not auto_config.bound_roles:
            return

        cond = reduce(or_, (r.as_q() for r in auto_config.bound_roles))
        team_memberships = (
            TeamMembership.objects.active()
            .filter(team__id__in=self.team.descendants(include_self=True))
            .filter(cond)
            .only("id", "person_id")
        )

        expected = {tm.id for tm in team_memberships}
        actual = set(
            self.groupmembership_set.values_list("team_membership_id", flat=True)
        )

        # remove extra
        for tm_id in actual - expected:
            for gm in self.groupmembership_set.filter(team_membership_id=tm_id):
                gm.delete()

        # add missing
        for tm_id in expected - actual:
            tm = next(tm for tm in team_memberships if tm.id == tm_id)
            GroupMembership.objects.only("id").get_or_create(
                person_id=tm.person_id,
                group=self,
                is_auto=True,
                defaults={"team_membership_id": tm.id},
            )

    @property
    def config(self):
        return config.AUTO_GROUP_CONFIGS[self.config_key]

    # pomocné funkce pro admin

    @admin.display(description="ID ve fóru", ordering="forum_id")
    def forum_link(self):
        if self.forum_id:
            return format_html(
                '<a href="{}{}" target="_blank">{}</a>',
                settings.FORUM_GROUP_URL,
                self.forum_id,
                self.forum_id,
            )
        return "-"

    @admin.display(description="název")
    def change_link(self):
        url = reverse("admin:organization_group_change", args=(self.id,))
        return format_html('<a href="{}">{}</a>', url, self.name)


class GroupMembership(models.Model):
    """
    Model vazby členství osoby ve skupině.
    """

    person = models.ForeignKey(
        "people.Person", verbose_name="osoba", on_delete=models.CASCADE
    )
    group = models.ForeignKey(Group, verbose_name="skupina", on_delete=models.CASCADE)
    team_membership = models.ForeignKey(
        TeamMembership,
        verbose_name="související členství v týmu",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    is_auto = models.BooleanField("auto", default=False)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)
    note = models.TextField("poznámka", null=True, blank=True)

    class Meta:
        verbose_name = "členství ve skupině"
        verbose_name_plural = "členství ve skupinách"
        unique_together = (("person", "group"),)
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.person} ~~ {self.group}"

    def save(self, *args, **kwargs):
        if self._state.adding is True:
            GroupMembershipLog.objects.create(
                event=GroupMembershipLog.ADD,
                person_id=self.person_id,
                group_id=self.group_id,
                is_auto=self.is_auto,
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        GroupMembershipLog.objects.create(
            event=GroupMembershipLog.REMOVE,
            person_id=self.person_id,
            group_id=self.group_id,
            is_auto=self.is_auto,
        )
        return super().delete(*args, **kwargs)

    # pomocné funkce pro admin

    @admin.display(description="související členství v týmu")
    def team_membership_link(self):
        url = reverse(
            "admin:organization_teammembership_change", args=(self.team_membership.id,)
        )
        return format_html(
            '<a href="{}">{} ~~ {}</a>',
            url,
            self.team_membership.get_role_display(),
            self.team_membership.team,
        )


class GroupMembershipLog(models.Model):
    """
    Model pro logování změn členství osoby ve skupině.
    """

    ADD = "add"
    REMOVE = "remove"
    EVENT_CHOICES = (
        (ADD, "přidání"),
        (REMOVE, "odebrání"),
    )

    event = models.CharField(
        "událost", max_length=10, choices=EVENT_CHOICES, db_index=True
    )
    person = models.ForeignKey(
        "people.Person", verbose_name="osoba", on_delete=models.CASCADE
    )
    group = models.ForeignKey(Group, verbose_name="skupina", on_delete=models.CASCADE)
    is_auto = models.BooleanField("auto", default=False)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)

    class Meta:
        verbose_name = "log změny členství ve skupině"
        verbose_name_plural = "log změn členství ve skupinách"
        ordering = ("-created_at",)

    def __str__(self):
        return f"{self.person} ~~ {self.get_event_display()} ~~ {self.group}"
