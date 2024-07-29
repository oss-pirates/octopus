import logging
import re
from datetime import date
from functools import partial, reduce
from operator import or_

from django.conf import settings
from django.contrib import admin
from django.db import models, transaction
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.text import slugify
from django_jsonform.models.fields import JSONField
from simple_history.models import HistoricalRecords
from tree_queries.models import TreeNode, TreeNodeForeignKey

from emails.models import EmailAccount
from octopus.utils import bool_icon_alt
from sync.connections import zulip_api

from . import config
from .config import TERMINATED_GROUP_NAME_PREFIX, MembershipCondition
from .managers import TeamMembershipQuerySet, TeamQuerySet

logger = logging.getLogger()


NAME_FORMAT_HELP = (
    f"Může obsahovat placeholdery:<br>"
    f"<tt>{config.TEAM_NAME_PLACEHOLDER}</tt> = název týmu (pro který se skupina vytváří dle zvoleného typu týmu)<br>"
    f"<tt>{config.TEAM_SHORTCUT_PLACEHOLDER}</tt> = zkratka týmu (pro který se skupina vytváří dle zvoleného typu týmu)<br>"
    f"<tt>{config.REGION_NAME_PLACEHOLDER}</tt> = název KS (pro týmy na úrovni KS a MS)<br>"
    f"<tt>{config.REGION_SHORTCUT_PLACEHOLDER}</tt> = zkratka KS (pro týmy na úrovni KS a MS)<br>"
    f"<tt>{config.DISTRICT_NAME_PLACEHOLDER}</tt> = název MS (pro týmy na úrovni MS)<br>"
    f"<tt>{config.DISTRICT_SHORTCUT_PLACEHOLDER}</tt> = zkratka MS (pro týmy na úrovni MS)"
)


class Team(TreeNode):
    """
    Model reprezentující Tým v organizační struktuře.

    Koukni na pomocné objects Manager metody v managers.TeamQuerySet
    """

    Level = config.Level
    Type = config.Type

    parent = TreeNodeForeignKey(
        "self",
        verbose_name="nadřazený tým",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="children",
        related_query_name="child",
    )
    type = models.CharField("typ", max_length=20, choices=Type.choices, db_index=True)
    level = models.CharField(
        "úroveň", max_length=10, choices=Level.choices, db_index=True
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
    note = models.TextField("poznámka", null=True, blank=True)
    established = models.DateField("datum založení", null=True, blank=True)
    terminated = models.DateField("datum zrušení", null=True, blank=True)
    jurisdiction = models.TextField("působnost", null=True, blank=True)
    documents_json = JSONField(
        "zakládací listiny apod.",
        blank=True,
        null=True,
        help_text="odkazy na usnesení o založení týmu, ustavující schůze, změny, zrušení, apod.",
        schema=config.DOCUMENTS_SCHEMA,
    )
    mailtrain_list_id = models.CharField(
        "CID Listu v databázi Mailtrain",
        unique=True,
        null=True,
        blank=True,
        max_length=20,
    )
    nalodeni_newsletter_id = models.IntegerField(
        "ID newsletteru v databázi Nalodění", unique=True, null=True, blank=True
    )
    zulip_id = models.IntegerField("Zulip kanál", null=True, blank=True)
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
        base_manager_name = "objects"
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
                self.parent.ancestors(include_self=True)
                .filter(type=Team.Type.KS)
                .first()
            )
            self.district = (
                self.parent.ancestors(include_self=True)
                .filter(type=Team.Type.MS)
                .first()
            )

        if self.type_config.shortcut_part:
            self.shortcut_part = self.type_config.shortcut_part

        if self.shortcut_part:
            if not re.fullmatch(r"[a-zA-Z0-9-]+", self.shortcut_part):
                raise ValueError(
                    "Shortcut part may contain only letters, numbers and minus."
                )

            self.shortcut = self.make_shortcut()

        if self.terminated:
            self.is_terminated = True

        super().save(*args, **kwargs)

        self._update_related_groups_names()

    @property
    def type_config(self):
        return config.TYPE_CONFIGS[self.type]

    @property
    def available_roles(self):
        return self.type_config.roles or {}

    @property
    def available_roles_choices(self):
        return [(k, v[0]) for k, v in self.available_roles.items()]

    @property
    def has_editable_members(self):
        return bool(self.available_roles and not self.type_config.auto_members)

    def full_name(self):
        if self.type == Team.Type.MS:
            return f"{self.region.name} – {self.name}"
        if self.type == Team.Type.KS:
            return self.name
        raise NotImplementedError("Team.full_name works now only for type KS or MS.")

    def make_shortcut(self):
        parts = []

        if (
            self.level == Team.Level.REGION
            and self.type != Team.Type.KS
            and self.region
        ):
            parts.append(self.region.shortcut_part)

        elif self.type == Team.Type.MS and self.region:
            parts.append(self.region.shortcut_part)

        elif self.level == Team.Level.DISTRICT and self.type != Team.Type.MS:
            if self.region:
                parts.append(self.region.shortcut_part)
            if self.district:
                parts.append(self.district.shortcut_part)

        parts.append(self.shortcut_part)
        return "-".join(parts)

    @property
    def group_email(self):
        if self.type in [Team.Type.PKS, Team.Type.PMS]:
            slug = slugify(self.name).replace("-", "")[3:]
            return f"{slug}@{settings.EMAIL_DOMAIN}"
        raise NotImplementedError("Team.group_email works only for type PKS or PMS.")

    def members_emails(self):
        tms = self.memberships.active().not_suspended().prefetch_related("person")
        return {tm.person.first_available_email for tm in tms}

    def _update_related_groups_names(self):
        for group in self.group_set.exclude(config=None).select_related(
            "config", "team", "team__region", "team__district"
        ):
            group.update_name()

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

    @admin.display(description="Zulip kanál", ordering="is_terminated")
    def zulip_id_link(self):
        if self.zulip_id:
            stream = zulip_api.get_stream(self.zulip_id)
            if stream:
                return format_html(
                    '<a href="{}" target="_blank"># {}</a>',
                    settings.ZULIP_CHANNEL_URL.format(self.zulip_id),
                    stream.name,
                )
        return "-"

    def full_name_links(self):
        if self.type == Team.Type.MS:
            return mark_safe(f"{self.parent_link()} – {self.change_link()}")
        if self.type == Team.Type.KS:
            return self.change_link()
        raise NotImplementedError(
            "Team.full_name_links works now only for type KS or MS."
        )


class TeamMembership(models.Model):
    """
    Model vazby členství osoby v Týmu.

    Koukni na pomocné objects Manager metody v managers.TeamMembershipQuerySet
    """

    Role = config.Role

    person = models.ForeignKey(
        "people.Person", verbose_name="osoba", on_delete=models.CASCADE
    )
    team = models.ForeignKey(
        Team,
        verbose_name="tým",
        on_delete=models.CASCADE,
        related_name="memberships",
        related_query_name="membership",
    )
    role = models.CharField("role", max_length=30, choices=Role.choices, db_index=True)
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
        base_manager_name = "objects"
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

        self.role_order = TeamMembership.Role.values.index(self.role)

        super().save(*args, **kwargs)

        self._process_auto_groups()
        self._reset_user_auth_groups()
        self._refresh_mailtrain_shares()

    def _process_auto_groups(self):
        group_configs = GroupConfig.objects.all()
        self.create_auto_groups(group_configs)
        self.update_auto_group_memberships(group_configs)

    def _reset_user_auth_groups(self):
        user = self.person.get_user()
        if user:
            from users.utils import reset_user_auth_groups  # circular import

            reset_user_auth_groups(user)

    def _refresh_mailtrain_shares(self):
        if self.team.mailtrainteamshare_set.exists():
            from sync.tasks import refresh_mailtrain_shares  # circular import

            transaction.on_commit(
                partial(refresh_mailtrain_shares.delay, self.person.id)
            )

    @admin.display(description="role", ordering="role")
    def get_role_display(self):
        if self.person.gender == self.person.Gender.MALE:
            return self.team.available_roles[self.role][1]
        if self.person.gender == self.person.Gender.FEMALE:
            return self.team.available_roles[self.role][2]
        return self.team.available_roles[self.role][0]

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
                type=self.team.type,
                shortcut=self.team.shortcut,
                role=self.role,
                is_suspended=self.is_suspended,
            )
        return MembershipCondition(
            type=self.team.type, shortcut=self.team.shortcut, role=self.role
        )

    def create_auto_groups(self, group_configs):
        result = []
        condition = self.membership_condition()
        for group_config in group_configs:
            # if group has conditional roles for creating, we don't create it
            # when just bound roles match
            if group_config.precondition_roles:
                group_roles = group_config.precondition_roles
            else:
                group_roles = group_config.bound_roles

            for group_role in group_roles:
                if condition == group_role:
                    team = (
                        self.team.ancestors(include_self=True)
                        .filter(type=group_config.team_type)
                        .last()
                    )
                    if team is None:
                        team = Team.objects.get(
                            parent_id=self.team.parent_id, type=group_config.team_type
                        )
                    group, created = Group.get_or_create(group_config, team)
                    result.append((group, created))
        return result

    def update_auto_group_memberships(self, group_configs):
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
            for group_config in group_configs:
                for group_role in group_config.bound_roles:
                    if condition == group_role:
                        team = team_ancestors.get(type=group_config.team_type)

                        try:
                            group = Group.objects.only("id").get(
                                config=group_config, team=team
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
                tm.update_auto_group_memberships(group_configs)


# Tohle se bude plést s django.contrib.auth.models.Group Ale prostě není dobrá
# alternativa. (Klidně tohle použijte jako epitaf na můj hrob.)
class Group(models.Model):
    """
    Model reprezentující Skupinu v organizační struktuře.
    """

    Management = config.Management

    config = models.ForeignKey(
        "GroupConfig",
        verbose_name="konfigurace",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    management = models.CharField(
        "správa", max_length=10, choices=Management.choices, db_index=True
    )
    name = models.CharField("název", unique=True, max_length=255)
    shortcut = models.CharField(
        "zkratka", max_length=50, unique=True, null=True, blank=True
    )
    rejman_code = models.CharField(
        "Rejmanův kód", max_length=50, unique=True, null=True, blank=True
    )
    team = models.ForeignKey(
        Team, verbose_name="pro tým", on_delete=models.PROTECT, null=True, blank=True
    )
    forum_id = models.IntegerField("ID ve fóru", unique=True, null=True, blank=True)
    redmine_id = models.IntegerField("ID v Redmine", unique=True, null=True, blank=True)
    sync_to_forum = models.BooleanField("sync do Fóra", default=False)
    sync_to_keycloak = models.BooleanField("sync do SSO", default=False)
    sync_to_nextcloud = models.BooleanField("sync do Mraku", default=False)
    sync_to_redmine = models.BooleanField("sync do Redmine", default=False)
    voting = models.BooleanField("hlasovací", default=False)
    note = models.TextField("poznámka", null=True, blank=True)
    system_identifier = models.CharField(
        "systémový identifikátor", max_length=50, null=True, blank=True, db_index=True
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "skupina"
        verbose_name_plural = "skupiny"
        ordering = ("name",)
        permissions = [("merge_groups", "Může slučovat skupiny")]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.rejman_code:
            self.rejman_code = self.shortcut

        if self.management == Group.Management.FORUM and self.sync_to_forum:
            raise ValueError("Can't sync to Forum group that is managed in Forum.")

        if self.sync_to_nextcloud and not self.rejman_code:
            raise ValueError("Can't sync to Nextcloud group without Rejman code.")

        if self.sync_to_keycloak and not self.rejman_code:
            raise ValueError("Can't sync to Keycloak group without Rejman code.")

        super().save(*args, **kwargs)

    @classmethod
    def get_or_create(cls, config, team):
        if team.type != config.team_type:
            raise ValueError(
                f"Wrong team type '{team.type}' for group config expecting '{config.team_type}'."
            )

        try:
            group = cls.objects.get(config=config, team=team)
            created = False
        except cls.DoesNotExist:
            group = cls.objects.create(
                config=config,
                team=team,
                management=config.management,
                shortcut=cls.make_shortcut(config, team),
                name=config.make_name(team),
                voting=config.voting,
            )
            created = True

        if created:
            group.update_auto_memberships()

        return group, created

    @staticmethod
    def make_shortcut(config, team):
        parts = []

        if team.level == Team.Level.REGION:
            if team.type == Team.Type.KS:
                parts.append(team.shortcut)
            else:
                parts.append(team.region.shortcut)
                parts.append(team.shortcut_part)

        if team.level == Team.Level.DISTRICT:
            if team.type == Team.Type.MS:
                parts.append(team.shortcut)
            else:
                parts.append(team.district.shortcut)
                parts.append(team.shortcut_part)

        if team.level == Team.Level.ROOT:
            ancestor = team.parent
            while ancestor:
                if ancestor.type == Team.Type.CEN:
                    parts.append(ancestor.shortcut)
                    break
                if ancestor.type == Team.Type.PARTY:
                    parts.append(ancestor.shortcut)
                    break
                ancestor = ancestor.parent
            parts.append(team.shortcut_part)

        if config.shortcut_part:
            parts.append(config.shortcut_part)

        return "_".join(parts).lower()

    def update_auto_memberships(self):
        if not self.config.bound_roles:
            return

        cond = reduce(or_, (r.as_q() for r in self.config.bound_roles))
        team_memberships = (
            TeamMembership.objects.active()
            .filter(team__id__in=self.team.descendants(include_self=True))
            .filter(cond)
            .only("id", "person_id")
        )

        expected = {tm.id for tm in team_memberships}
        actual = set(self.memberships.values_list("team_membership_id", flat=True))

        # remove extra
        for tm_id in actual - expected:
            for gm in self.memberships.filter(team_membership_id=tm_id):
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

    def update_name(self):
        if self.config:
            name = self.config.make_name(self.team)
        else:
            name = self.name

        if self.team.is_terminated and not name.startswith(
            TERMINATED_GROUP_NAME_PREFIX
        ):
            name = f"{TERMINATED_GROUP_NAME_PREFIX} {name}"

        if not self.team.is_terminated and name.startswith(
            TERMINATED_GROUP_NAME_PREFIX
        ):
            name = name[len(TERMINATED_GROUP_NAME_PREFIX) + 1 :]

        if name != self.name:
            self.name = name
            self.save()

    def update_email_alias_targets(self):
        for account in self.emailaccount_set.filter(
            type=EmailAccount.Type.ALIAS, is_active=True
        ):
            account.refresh_group_alias_targets()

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

    @admin.display(description="ID v Redmine", ordering="redmine_id")
    def redmine_link(self):
        if self.redmine_id:
            return format_html(
                '<a href="{}/groups/{}/edit" target="_blank">{}</a>',
                settings.REDMINE_URL,
                self.redmine_id,
                self.redmine_id,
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
        "people.Person",
        verbose_name="osoba",
        on_delete=models.CASCADE,
        related_name="group_memberships",
        related_query_name="group_membership",
    )
    group = models.ForeignKey(
        Group,
        verbose_name="skupina",
        on_delete=models.CASCADE,
        related_name="memberships",
        related_query_name="membership",
    )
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
        adding = self._state.adding is True

        if adding:
            self._log_add()

        super().save(*args, **kwargs)

        if adding:
            self.group.update_email_alias_targets()

    def delete(self, *args, **kwargs):
        self._log_remove()

        result = super().delete(*args, **kwargs)

        self.group.update_email_alias_targets()

        return result

    def _log_add(self):
        GroupMembershipLog.objects.create(
            event=GroupMembershipLog.ADD,
            person_id=self.person_id,
            group_id=self.group_id,
            is_auto=self.is_auto,
        )

    def _log_remove(self):
        GroupMembershipLog.objects.create(
            event=GroupMembershipLog.REMOVE,
            person_id=self.person_id,
            group_id=self.group_id,
            is_auto=self.is_auto,
        )

    # pomocné funkce pro admin

    @admin.display(description="související členství v týmu")
    def team_membership_link(self):
        if not self.team_membership:
            return "-"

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


class GroupConfig(models.Model):
    """
    Konfigurace automaticky vytvářených skupin.
    """

    name = models.CharField("název konfigurace", unique=True, max_length=255)
    team_type = models.CharField("typ týmu", max_length=20, choices=Team.Type.choices)
    shortcut_part = models.CharField(
        "specifická část zkratky", max_length=50, null=True, blank=True
    )
    management = models.CharField(
        "správa",
        max_length=10,
        choices=Group.Management.choices,
        default=Group.Management.AUTO,
    )
    name_format = models.CharField(
        "formát názvu",
        max_length=255,
        default=config.TEAM_NAME_PLACEHOLDER,
        help_text=NAME_FORMAT_HELP,
    )
    voting = models.BooleanField("hlasovací", default=False)
    forum_priority = models.IntegerField("priorita ve fóru", default=100000)
    bound_roles_json = JSONField(
        "podmínky pro členství ve skupině",
        blank=True,
        null=True,
        schema=config.MEMBERSHIP_CONDITIONS_SCHEMA,
    )
    precondition_roles_json = JSONField(
        "vytvořit skupinu jen když existují",
        blank=True,
        null=True,
        schema=config.MEMBERSHIP_CONDITIONS_SCHEMA,
    )

    class Meta:
        verbose_name = "konfigurace skupiny"
        verbose_name_plural = "konfigurace skupin"
        unique_together = (("team_type", "shortcut_part"),)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.shortcut_part:
            self.shortcut_part = self.shortcut_part.lower()

            if not re.fullmatch(r"[a-z0-9-]+", self.shortcut_part):
                raise ValueError(
                    "Shortcut part may contain only letters, numbers or minus."
                )

            if self.shortcut_part.startswith("-") or self.shortcut_part.endswith("-"):
                raise ValueError("Shortcut part can't start or end with minus.")

        super().save(*args, **kwargs)

        self._refresh_groups()

    def _refresh_groups(self):
        from .tasks import refresh_groups  # circular import

        transaction.on_commit(refresh_groups.delay)

    @property
    def bound_roles(self):
        if self.bound_roles_json:
            return [MembershipCondition.from_dict(d) for d in self.bound_roles_json]
        return []

    @property
    def precondition_roles(self):
        if self.precondition_roles_json:
            return [
                MembershipCondition.from_dict(d) for d in self.precondition_roles_json
            ]
        return []

    def make_name(self, team):
        if team.type == Team.Type.KS:
            region = team
        else:
            region = team.region

        if team.type == Team.Type.MS:
            district = team
        else:
            district = team.district

        params = {
            "team_name": team.name,
            "team_shortcut": team.shortcut,
            "region_name": region.name if region else "",
            "region_shortcut": region.shortcut if region else "",
            "district_name": district.name if district else "",
            "district_shortcut": district.shortcut if district else "",
        }
        name = self.name_format.format(**params)

        if team.is_terminated:
            name = f"{TERMINATED_GROUP_NAME_PREFIX} {name}"

        return name
