from collections import defaultdict
from dataclasses import dataclass

from django.db.models import Q, TextChoices

###############################################################################
# Konfigurace Týmů

# definice úrovní
class Level(TextChoices):
    ROOT = "root", "celostátní"
    REGION = "region", "krajská"
    DISTRICT = "district", "místní"


# typy na celostátní úrovni
PARTY = "party"
CEN = "cen"
CF = "cf"
RP = "rp"
RV = "rv"
JRV = "jrv"
KK = "kk"
RK = "rk"
DEPARTMENT = "department"
COMMISSION = "commission"
VS = "vs"
VV = "vv"
REGP = "regp"
TEAM = "team"

# typy na krajské úrovni
KS = "ks"
KF = "kf"
PKS = "pks"
KS_REGP = "ks_regp"
KOKS = "koks"
KS_DEPARTMENT = "ks_department"
KS_COMMISSION = "ks_commission"
KS_VS = "ks_vs"
KS_VV = "ks_vv"
KS_VK = "ks_vk"
KS_TEAM = "ks_team"

# typy na místní úrovni
MS = "ms"
MF = "mf"
PMS = "pms"
MS_REGP = "ms_regp"
MS_VS = "ms_vs"
MS_VV = "ms_vv"
MS_VK = "ms_vk"
MS_TEAM = "ms_team"

# role v týmu
class Role(TextChoices):
    MEMBER = "member"
    GUEST_MEMBER = "guest_member"
    HEAD = "head"
    DEPUTY_1 = "deputy_1"
    DEPUTY_2 = "deputy_2"
    DEPUTY_3 = "deputy_3"
    DEPUTY_4 = "deputy_4"
    ASSISTANT = "assistant"
    CF_REPRESENTATIVE = "cf_representative"
    KF_REPRESENTATIVE = "kf_representative"


# role s tituly do konfigurace týmů
roles_member_only = {Role.MEMBER: "člen/ka"}
roles_team = {
    Role.MEMBER: "člen/ka",
    Role.HEAD: "vedoucí",
    Role.ASSISTANT: "asistent/ka",
}
roles_forum = {Role.MEMBER: "člen/ka", Role.GUEST_MEMBER: "hostující člen/ka"}
roles_presidium = {
    Role.HEAD: "předseda/kyně",
    Role.DEPUTY_1: "1. místopředseda/kyně",
    Role.DEPUTY_2: "2. místopředseda/kyně",
    Role.DEPUTY_3: "3. místopředseda/kyně",
    Role.DEPUTY_4: "4. místopředseda/kyně",
    Role.ASSISTANT: "asistent/ka",
}
roles_commission = {
    Role.MEMBER: "člen/ka",
    Role.HEAD: "předseda/kyně",
    Role.DEPUTY_1: "místopředseda/kyně",
    Role.ASSISTANT: "asistent/ka",
}
roles_head = {
    Role.MEMBER: "člen/ka",
    Role.HEAD: "vedoucí",
    Role.DEPUTY_1: "zástupce/kyně vedoucí/ho",
    Role.ASSISTANT: "asistent/ka",
}
roles_regp = {Role.MEMBER: "příznivec/kyně"}
roles_vs = {Role.MEMBER: "člen/ka", Role.HEAD: "volební manažer/ka"}


@dataclass(frozen=True)
class TeamTypeConfig:
    """
    Konfigurace typu týmu.

    is_singleton = v rámci nadřazeného týmu může existovat jen jednou
    """

    type: str
    name: str
    level: str
    subtypes: tuple = None
    is_singleton: bool = False
    shortcut_part: str = None
    roles: dict = None  # slovník {role: "pojmenování"}
    hide_members: bool = False
    auto_members: bool = False
    suspendable: bool = False
    expected_end: bool = False
    name_prefix: str = None


TYPE_CONFIGS = {
    team_config.type: team_config
    for team_config in (
        ####################################
        # celostátní úroveň
        ####################################
        TeamTypeConfig(
            type=PARTY,
            name="(ce) strana",
            level=Level.ROOT,
            subtypes=(CEN, KS, TEAM),
            is_singleton=True,
            shortcut_part="PIR",
        ),
        TeamTypeConfig(
            type=CEN,
            name="(ce) centrála",
            level=Level.ROOT,
            subtypes=(CF, REGP, RP, RV, KK, RK, DEPARTMENT, COMMISSION, TEAM),
            is_singleton=True,
            shortcut_part="CEN",
        ),
        TeamTypeConfig(
            type=CF,
            name="(ce) CF",
            level=Level.ROOT,
            subtypes=(TEAM,),
            is_singleton=True,
            shortcut_part="CF",
            roles=roles_member_only,
            hide_members=True,
            auto_members=True,
            suspendable=True,
        ),
        TeamTypeConfig(
            type=RP,
            name="(ce) RP",
            level=Level.ROOT,
            subtypes=(VS, VV, TEAM),
            is_singleton=True,
            shortcut_part="RP",
            expected_end=True,
            roles=roles_presidium,
        ),
        TeamTypeConfig(
            type=RV,
            name="(ce) RV",
            level=Level.ROOT,
            subtypes=(JRV, TEAM),
            is_singleton=True,
            shortcut_part="RV",
            expected_end=True,
            roles={
                Role.CF_REPRESENTATIVE: "zástupce/kyně celostátního fóra",
                Role.KF_REPRESENTATIVE: "zástupce/kyně krajského fóra",
                Role.ASSISTANT: "asistent/ka",
            },
        ),
        TeamTypeConfig(
            type=JRV,
            name="(ce) JRV",
            level=Level.ROOT,
            is_singleton=True,
            shortcut_part="JRV",
            expected_end=True,
            roles={Role.MEMBER: "jednatel/ka", Role.HEAD: "vedoucí jednatel/ka"},
        ),
        TeamTypeConfig(
            type=KK,
            name="(ce) KK",
            level=Level.ROOT,
            subtypes=(TEAM,),
            is_singleton=True,
            shortcut_part="KK",
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=RK,
            name="(ce) RK",
            level=Level.ROOT,
            subtypes=(TEAM,),
            is_singleton=True,
            shortcut_part="RK",
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=DEPARTMENT,
            name="(ce) odbor",
            level=Level.ROOT,
            subtypes=(TEAM,),
            expected_end=True,
            roles=roles_head,
        ),
        TeamTypeConfig(
            type=COMMISSION,
            name="(ce) komise",
            level=Level.ROOT,
            subtypes=(TEAM,),
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=VS,
            name="(ce) volební štáb",
            level=Level.ROOT,
            subtypes=(TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=VV,
            name="(ce) volební výbor",
            level=Level.ROOT,
            subtypes=(TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=REGP,
            name="(ce) registrovaní příznivci",
            level=Level.ROOT,
            is_singleton=True,
            shortcut_part="RegP",
            roles=roles_regp,
            hide_members=True,
            auto_members=True,
            suspendable=True,
        ),
        TeamTypeConfig(
            type=TEAM,
            name="(ce) tým",
            level=Level.ROOT,
            subtypes=(TEAM,),
            roles=roles_team,
        ),
        ####################################
        # krajská úroveň
        ####################################
        TeamTypeConfig(
            type=KS,
            name="(ks) KS",
            level=Level.REGION,
            subtypes=(
                MS,
                KF,
                KS_REGP,
                KOKS,
                PKS,
                KS_DEPARTMENT,
                KS_COMMISSION,
                KS_TEAM,
            ),
            name_prefix="KS ",
        ),
        TeamTypeConfig(
            type=KF,
            name="(ks) KF",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            is_singleton=True,
            shortcut_part="KF",
            roles=roles_forum,
            auto_members=True,
            suspendable=True,
            name_prefix="KF ",
        ),
        TeamTypeConfig(
            type=PKS,
            name="(ks) PKS",
            level=Level.REGION,
            subtypes=(KS_VS, KS_VK, KS_VV, KS_TEAM),
            is_singleton=True,
            shortcut_part="PKS",
            expected_end=True,
            roles=roles_presidium,
            name_prefix="PKS ",
        ),
        TeamTypeConfig(
            type=KS_REGP,
            name="(ks) registrovaní příznivci",
            level=Level.REGION,
            is_singleton=True,
            shortcut_part="RegP",
            roles=roles_regp,
            auto_members=True,
            suspendable=True,
            name_prefix="RegP ",
        ),
        TeamTypeConfig(
            type=KOKS,
            name="(ks) koordinátoři",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            is_singleton=True,
            shortcut_part="KoKs",
            roles={Role.MEMBER: "koordinátor/ka"},
            name_prefix="KoKs ",
        ),
        TeamTypeConfig(
            type=KS_DEPARTMENT,
            name="(ks) krajský odbor",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            expected_end=True,
            roles=roles_head,
        ),
        TeamTypeConfig(
            type=KS_COMMISSION,
            name="(ks) krajská komise",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=KS_VS,
            name="(ks) volební štáb",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=KS_VV,
            name="(ks) volební výbor",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=KS_VK,
            name="(ks) volební komise",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=KS_TEAM,
            name="(ks) tým",
            level=Level.REGION,
            subtypes=(KS_TEAM,),
            roles=roles_team,
        ),
        ####################################
        # místní úroveň
        ####################################
        TeamTypeConfig(
            type=MS,
            name="(ms) MS",
            level=Level.DISTRICT,
            subtypes=(MF, MS_REGP, PMS, MS_TEAM),
            name_prefix="MS ",
        ),
        TeamTypeConfig(
            type=MF,
            name="(ms) MF",
            level=Level.DISTRICT,
            subtypes=(MS_TEAM,),
            is_singleton=True,
            shortcut_part="MF",
            roles=roles_forum,
            auto_members=True,
            suspendable=True,
            name_prefix="MF ",
        ),
        TeamTypeConfig(
            type=PMS,
            name="(ms) PMS",
            level=Level.DISTRICT,
            subtypes=(MS_VS, MS_VV, MS_VK, MS_TEAM),
            is_singleton=True,
            shortcut_part="PMS",
            expected_end=True,
            roles=roles_presidium,
            name_prefix="PMS ",
        ),
        TeamTypeConfig(
            type=MS_REGP,
            name="(ms) registrovaní příznivci",
            level=Level.DISTRICT,
            is_singleton=True,
            roles=roles_regp,
            shortcut_part="RegP",
            auto_members=True,
            suspendable=True,
            name_prefix="RegP ",
        ),
        TeamTypeConfig(
            type=MS_VS,
            name="(ms) volební štáb",
            level=Level.DISTRICT,
            subtypes=(MS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=MS_VV,
            name="(ms) volební výbor",
            level=Level.DISTRICT,
            subtypes=(MS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=MS_VK,
            name="(ms) volební komise",
            level=Level.DISTRICT,
            subtypes=(MS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=MS_TEAM,
            name="(ms) tým",
            level=Level.DISTRICT,
            subtypes=(MS_TEAM,),
            roles=roles_team,
        ),
    )
}


ROOT_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == Level.ROOT)
REGION_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == Level.REGION)
DISTRICT_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == Level.DISTRICT)

VALID_PARENT_TYPES = defaultdict(set)
for conf in TYPE_CONFIGS.values():
    if conf.subtypes:
        for subtype in conf.subtypes:
            VALID_PARENT_TYPES[subtype].add(conf.type)


###############################################################################
# Konfigurace Skupin

# správa skupiny
class Management(TextChoices):
    AUTO = "auto", "automatická"
    SEMIAUTO = "semiauto", "kombinovaná"
    MANUAL = "manual", "manuální"


@dataclass(frozen=True)
class MembershipCondition:
    """Podmínka členství v týmu."""

    ANY = None

    role: str  # TeamMembership.role
    type: str = ANY  # Team.type
    shortcut: str = ANY  # Team.shortcut
    is_suspended: bool = ANY  # TeamMembership.is_suspended

    def __eq__(self, other):
        same_role = self.role == other.role

        if (self.type is self.ANY and other.shortcut is self.ANY) or (
            self.shortcut is self.ANY and other.type is self.ANY
        ):
            raise ValueError(
                f"I'm not a wizard! Type and shortcut conditions mismatch for {self} and {other}"
            )

        if self.type is self.ANY or other.type is self.ANY:
            same_type = True
        else:
            same_type = self.type == other.type

        if self.shortcut is self.ANY or other.shortcut is self.ANY:
            same_shortcut = True
        else:
            same_shortcut = self.shortcut == other.shortcut

        if self.is_suspended is self.ANY or other.is_suspended is self.ANY:
            same_suspended = True
        else:
            same_suspended = self.is_suspended == other.is_suspended

        return all((same_role, same_type, same_shortcut, same_suspended))

    def as_q(self):
        # tohle je hrozně cool!
        params = {"role": self.role}
        if self.type is not self.ANY:
            params["team__type"] = self.type
        if self.shortcut is not self.ANY:
            params["team__shortcut"] = self.shortcut
        if self.is_suspended is not self.ANY:
            params["is_suspended"] = self.is_suspended
        return Q(**params)


@dataclass(frozen=True)
class AutoGroupConfig:
    """
    Konfigurace automaticky vytvářených Group.
    """

    key: str  # unikátní identifikátor konfigurace skupiny
    team_type: str  # typ týmu pro který se skupina generuje
    shortcut_part: str  # Group.shortcut part
    management: str  # Group.management
    bound_roles: set  # {MembershipCondition(), ...}
    name_format: str = "{team_name}"  # Group.name format string
    create_when_roles: set = None  # vytvořit až když jsou osoby v roli
    forum_priority: int = 9999  # priorita skupiny ve fóru jako výchozí uživatele


_auto_group_configs = (
    ####################################
    # celostátní úroveň
    ####################################
    AutoGroupConfig(
        key="cf_clenove",
        team_type=CF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=CF, role=Role.MEMBER, is_suspended=False),
        },
        forum_priority=1000,
    ),
    AutoGroupConfig(
        key="cf_pozastaveni",
        team_type=CF,
        name_format="Pozastavené členství",
        shortcut_part="pozastaveni",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=CF, role=Role.MEMBER, is_suspended=True),
        },
        forum_priority=1000,
    ),
    AutoGroupConfig(
        key="regp_regp",
        team_type=REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=REGP, role=Role.MEMBER, is_suspended=False),
        },
        forum_priority=2000,
    ),
    AutoGroupConfig(
        key="cen_clenove-regp",
        team_type=CEN,
        name_format="Členové strany a registrovaní příznivci",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=CF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=REGP, role=Role.MEMBER, is_suspended=False),
        },
    ),
    AutoGroupConfig(
        key="party_predsedove-ks",
        team_type=PARTY,
        name_format="Předsedové KS",
        shortcut_part="predsedove-ks",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.HEAD),
        },
    ),
    AutoGroupConfig(
        key="party_predsedove-ms",
        team_type=PARTY,
        name_format="Předsedové MS",
        shortcut_part="predsedove-ms",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PMS, role=Role.HEAD),
        },
    ),
    AutoGroupConfig(
        key="party_clenove-pks",
        team_type=PARTY,
        name_format="Členové PKS",
        shortcut_part="clenove-pks",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.HEAD),
            MembershipCondition(type=PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=PKS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="party_clenove-pms",
        team_type=PARTY,
        name_format="Členové PMS",
        shortcut_part="clenove-pms",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PMS, role=Role.HEAD),
            MembershipCondition(type=PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=PMS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="party_clenove-pos",
        team_type=PARTY,
        name_format="Členové POS",
        shortcut_part="clenove-pos",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.HEAD),
            MembershipCondition(type=PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=PKS, role=Role.DEPUTY_4),
            MembershipCondition(type=PMS, role=Role.HEAD),
            MembershipCondition(type=PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=PMS, role=Role.DEPUTY_4),
        },
    ),
    ####################################
    # krajská úroveň
    ####################################
    AutoGroupConfig(
        key="kf_clenove",
        team_type=KF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=600,
    ),
    AutoGroupConfig(
        key="kf_hostujici",
        team_type=KF,
        name_format="{team_name} hostující",
        shortcut_part="hostujici",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=700,
    ),
    AutoGroupConfig(
        key="kf_bez-hostujicich",
        team_type=KF,
        name_format="{team_name} bez hostujících",
        shortcut_part="bez-hostujicich",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KF, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=700,
    ),
    AutoGroupConfig(
        key="ks_regp_regp",
        team_type=KS_REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KS_REGP, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=KS_REGP, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=1600,
    ),
    AutoGroupConfig(
        key="ks_clenove-regp",
        team_type=KS,
        name_format="{team_name} členové a RegP",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
            MembershipCondition(type=KS_REGP, role=Role.MEMBER, is_suspended=False),
        },
    ),
    AutoGroupConfig(
        key="ks_clenove-bez-hostujicich-regp",
        team_type=KS,
        name_format="{team_name} členové bez hostujících a RegP",
        shortcut_part="clenove-bez-hostujicich-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=KS_REGP, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=KF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
    ),
    AutoGroupConfig(
        key="pks_clenove",
        team_type=PKS,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.HEAD),
            MembershipCondition(type=PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=PKS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="pks_asistenti",
        team_type=PKS,
        name_format="{team_name} asistenti",
        shortcut_part="asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.ASSISTANT),
        },
        create_when_roles={
            MembershipCondition(type=PKS, role=Role.ASSISTANT),
        },
    ),
    AutoGroupConfig(
        key="pks_clenove-asistenti",
        team_type=PKS,
        name_format="{team_name} členové a asistenti",
        shortcut_part="clenove-asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PKS, role=Role.HEAD),
            MembershipCondition(type=PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=PKS, role=Role.DEPUTY_4),
            MembershipCondition(type=PKS, role=Role.ASSISTANT),
        },
        create_when_roles={
            MembershipCondition(type=PKS, role=Role.ASSISTANT),
        },
    ),
    ####################################
    # místní úroveň
    ####################################
    AutoGroupConfig(
        key="mf_clenove",
        team_type=MF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=300,
    ),
    AutoGroupConfig(
        key="mf_hostujici",
        team_type=MF,
        name_format="{team_name} hostující",
        shortcut_part="hostujici",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=400,
    ),
    AutoGroupConfig(
        key="mf_bez-hostujicich",
        team_type=MF,
        name_format="{team_name} bez hostujících",
        shortcut_part="bez-hostujicich",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MF, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=400,
    ),
    AutoGroupConfig(
        key="ms_regp_regp",
        team_type=MS_REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MS_REGP, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=MS_REGP, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
        forum_priority=1300,
    ),
    AutoGroupConfig(
        key="ms_clenove-regp",
        team_type=MS,
        name_format="{team_name} členové a RegP",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
            MembershipCondition(type=MS_REGP, role=Role.MEMBER, is_suspended=False),
        },
    ),
    AutoGroupConfig(
        key="ms_clenove-bez-hostujicich-regp",
        team_type=MS,
        name_format="{team_name} členové bez hostujících a RegP",
        shortcut_part="clenove-bez-hostujicich-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=MS_REGP, role=Role.MEMBER, is_suspended=False),
        },
        create_when_roles={
            MembershipCondition(type=MF, role=Role.GUEST_MEMBER, is_suspended=False),
        },
    ),
    AutoGroupConfig(
        key="pms_clenove",
        team_type=PMS,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PMS, role=Role.HEAD),
            MembershipCondition(type=PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=PMS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="pms_asistenti",
        team_type=PMS,
        name_format="{team_name} asistenti",
        shortcut_part="asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PMS, role=Role.ASSISTANT),
        },
        create_when_roles={
            MembershipCondition(type=PMS, role=Role.ASSISTANT),
        },
    ),
    AutoGroupConfig(
        key="pms_clenove-asistenti",
        team_type=PMS,
        name_format="{team_name} členové a asistenti",
        shortcut_part="clenove-asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=PMS, role=Role.HEAD),
            MembershipCondition(type=PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=PMS, role=Role.DEPUTY_4),
            MembershipCondition(type=PMS, role=Role.ASSISTANT),
        },
        create_when_roles={
            MembershipCondition(type=PMS, role=Role.ASSISTANT),
        },
    ),
)

# check that group keys are unique
assert len(_auto_group_configs) == len(set(c.key for c in _auto_group_configs))

AUTO_GROUP_CONFIGS = {
    auto_config.key: auto_config for auto_config in _auto_group_configs
}
