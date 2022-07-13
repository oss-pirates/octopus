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


# typy týmů
class Type(TextChoices):
    # typy na celostátní úrovni
    PARTY = "party", "(ce) strana"
    CEN = "cen", "(ce) centrála"
    CF = "cf", "(ce) CF"
    RP = "rp", "(ce) RP"
    RV = "rv", "(ce) RV"
    JRV = "jrv", "(ce) JRV"
    KK = "kk", "(ce) KK"
    RK = "rk", "(ce) RK"
    DEPARTMENT = "department", "(ce) odbor"
    COMMISSION = "commission", "(ce) komise"
    VS = "vs", "(ce) volební štáb"
    VV = "vv", "(ce) volební výbor"
    REGP = "regp", "(ce) registrovaní příznivci"
    TEAM = "team", "(ce) tým"

    # typy na krajské úrovni
    KS = "ks", "(ks) KS"
    KF = "kf", "(ks) KF"
    PKS = "pks", "(ks) PKS"
    KS_REGP = "ks_regp", "(ks) registrovaní příznivci"
    KOKS = "koks", "(ks) koordinátor"
    KS_DEPARTMENT = "ks_department", "(ks) krajský odbor"
    KS_COMMISSION = "ks_commission", "(ks) krajská komise"
    KS_VS = "ks_vs", "(ks) volební štáb"
    KS_VV = "ks_vv", "(ks) volební výbor"
    KS_VK = "ks_vk", "(ks) volební komise"
    KS_TEAM = "ks_team", "(ks) tým"

    # typy na místní úrovni
    MS = "ms", "(ms) MS"
    MF = "mf", "(ms) MF"
    PMS = "pms", "(ms) PMS"
    MS_REGP = "ms_regp", "(ms) registrovaní příznivci"
    MS_VS = "ms_vs", "(ms) volební štáb"
    MS_VV = "ms_vv", "(ms) volební výbor"
    MS_VK = "ms_vk", "(ms) volební komise"
    MS_TEAM = "ms_team", "(ms) tým"


# role v týmu
class Role(TextChoices):
    MEMBER = "member", "člen"
    GUEST_MEMBER = "guest_member", "hostující člen"
    HEAD = "head", "předseda / vedoucí"
    DEPUTY_1 = "deputy_1", "1. místopředseda / zástupce vedoucího"
    DEPUTY_2 = "deputy_2", "2. místopředseda"
    DEPUTY_3 = "deputy_3", "3. místopředseda"
    DEPUTY_4 = "deputy_4", "4. místopředseda"
    ASSISTANT = "assistant", "asistent"
    CF_REPRESENTATIVE = "cf_representative", "zástupce CF"
    KF_REPRESENTATIVE = "kf_representative", "zástupce KF"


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
            type=Type.PARTY,
            name=Type.PARTY.label,
            level=Level.ROOT,
            subtypes=(Type.CEN, Type.KS, Type.TEAM),
            is_singleton=True,
            shortcut_part="PIR",
        ),
        TeamTypeConfig(
            type=Type.CEN,
            name=Type.CEN.label,
            level=Level.ROOT,
            subtypes=(
                Type.CF,
                Type.REGP,
                Type.RP,
                Type.RV,
                Type.KK,
                Type.RK,
                Type.DEPARTMENT,
                Type.COMMISSION,
                Type.TEAM,
            ),
            is_singleton=True,
            shortcut_part="CEN",
        ),
        TeamTypeConfig(
            type=Type.CF,
            name=Type.CF.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="CF",
            roles=roles_member_only,
            hide_members=True,
            auto_members=True,
            suspendable=True,
        ),
        TeamTypeConfig(
            type=Type.RP,
            name=Type.RP.label,
            level=Level.ROOT,
            subtypes=(Type.VS, Type.VV, Type.TEAM),
            is_singleton=True,
            shortcut_part="RP",
            expected_end=True,
            roles=roles_presidium,
        ),
        TeamTypeConfig(
            type=Type.RV,
            name=Type.RV.label,
            level=Level.ROOT,
            subtypes=(Type.JRV, Type.TEAM),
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
            type=Type.JRV,
            name=Type.JRV.label,
            level=Level.ROOT,
            is_singleton=True,
            shortcut_part="JRV",
            expected_end=True,
            roles={Role.MEMBER: "jednatel/ka", Role.HEAD: "vedoucí jednatel/ka"},
        ),
        TeamTypeConfig(
            type=Type.KK,
            name=Type.KK.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="KK",
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=Type.RK,
            name=Type.RK.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="RK",
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=Type.DEPARTMENT,
            name=Type.DEPARTMENT.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            expected_end=True,
            roles=roles_head,
        ),
        TeamTypeConfig(
            type=Type.COMMISSION,
            name=Type.COMMISSION.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=Type.VS,
            name=Type.VS.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="CVS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=Type.VV,
            name=Type.VV.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=Type.REGP,
            name=Type.REGP.label,
            level=Level.ROOT,
            is_singleton=True,
            shortcut_part="RegP",
            roles=roles_regp,
            hide_members=True,
            auto_members=True,
            suspendable=True,
        ),
        TeamTypeConfig(
            type=Type.TEAM,
            name=Type.TEAM.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            roles=roles_team,
        ),
        ####################################
        # krajská úroveň
        ####################################
        TeamTypeConfig(
            type=Type.KS,
            name=Type.KS.label,
            level=Level.REGION,
            subtypes=(
                Type.MS,
                Type.KF,
                Type.KS_REGP,
                Type.KOKS,
                Type.PKS,
                Type.KS_DEPARTMENT,
                Type.KS_COMMISSION,
                Type.KS_TEAM,
            ),
            name_prefix="KS ",
        ),
        TeamTypeConfig(
            type=Type.KF,
            name=Type.KF.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="KF",
            roles=roles_forum,
            auto_members=True,
            suspendable=True,
            name_prefix="KF ",
        ),
        TeamTypeConfig(
            type=Type.PKS,
            name=Type.PKS.label,
            level=Level.REGION,
            subtypes=(Type.KS_VS, Type.KS_VK, Type.KS_VV, Type.KS_TEAM),
            is_singleton=True,
            shortcut_part="PKS",
            expected_end=True,
            roles=roles_presidium,
            name_prefix="PKS ",
        ),
        TeamTypeConfig(
            type=Type.KS_REGP,
            name=Type.KS_REGP.label,
            level=Level.REGION,
            is_singleton=True,
            shortcut_part="RegP",
            roles=roles_regp,
            auto_members=True,
            suspendable=True,
            name_prefix="RegP ",
        ),
        TeamTypeConfig(
            type=Type.KOKS,
            name=Type.KOKS.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="KoKs",
            roles={Role.MEMBER: "koordinátor/ka"},
            name_prefix="KoKs ",
        ),
        TeamTypeConfig(
            type=Type.KS_DEPARTMENT,
            name=Type.KS_DEPARTMENT.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            expected_end=True,
            roles=roles_head,
        ),
        TeamTypeConfig(
            type=Type.KS_COMMISSION,
            name=Type.KS_COMMISSION.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            expected_end=True,
            roles=roles_commission,
        ),
        TeamTypeConfig(
            type=Type.KS_VS,
            name=Type.KS_VS.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=Type.KS_VV,
            name=Type.KS_VV.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=Type.KS_VK,
            name=Type.KS_VK.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=Type.KS_TEAM,
            name=Type.KS_TEAM.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            roles=roles_team,
        ),
        ####################################
        # místní úroveň
        ####################################
        TeamTypeConfig(
            type=Type.MS,
            name=Type.MS.label,
            level=Level.DISTRICT,
            subtypes=(Type.MF, Type.MS_REGP, Type.PMS, Type.MS_TEAM),
            name_prefix="MS ",
        ),
        TeamTypeConfig(
            type=Type.MF,
            name=Type.MF.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="MF",
            roles=roles_forum,
            auto_members=True,
            suspendable=True,
            name_prefix="MF ",
        ),
        TeamTypeConfig(
            type=Type.PMS,
            name=Type.PMS.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_VS, Type.MS_VV, Type.MS_VK, Type.MS_TEAM),
            is_singleton=True,
            shortcut_part="PMS",
            expected_end=True,
            roles=roles_presidium,
            name_prefix="PMS ",
        ),
        TeamTypeConfig(
            type=Type.MS_REGP,
            name=Type.MS_REGP.label,
            level=Level.DISTRICT,
            is_singleton=True,
            roles=roles_regp,
            shortcut_part="RegP",
            auto_members=True,
            suspendable=True,
            name_prefix="RegP ",
        ),
        TeamTypeConfig(
            type=Type.MS_VS,
            name=Type.MS_VS.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
        ),
        TeamTypeConfig(
            type=Type.MS_VV,
            name=Type.MS_VV.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=Type.MS_VK,
            name=Type.MS_VK.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
        ),
        TeamTypeConfig(
            type=Type.MS_TEAM,
            name=Type.MS_TEAM.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            roles=roles_team,
        ),
    )
}

VALID_PARENT_TYPES = defaultdict(set)
for conf in TYPE_CONFIGS.values():
    if conf.subtypes:
        for subtype in conf.subtypes:
            VALID_PARENT_TYPES[subtype].add(conf.type)


###############################################################################
# Konfigurace Skupin

JSON_ANY = "*"
JSON_YES = "yes"
JSON_NO = "no"

# správa skupiny
class Management(TextChoices):
    AUTO = "auto", "automatická"
    SEMIAUTO = "semiauto", "kombinovaná"
    MANUAL = "manual", "manuální"
    FORUM = "forum", "fórum"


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

    @classmethod
    def from_dict(cls, data):
        type = cls.ANY if data["type"] == JSON_ANY else data["type"]
        role = cls.ANY if data["role"] == JSON_ANY else data["role"]
        shortcut = cls.ANY if data["shortcut"] == JSON_ANY else data["shortcut"]
        if data["is_suspended"] == JSON_ANY:
            is_suspended = MembershipCondition.ANY
        elif data["is_suspended"] == JSON_YES:
            is_suspended = True
        elif data["is_suspended"] == JSON_NO:
            is_suspended = False
        else:
            raise ValueError(
                "Wrong value of 'is_suspended' in membership condition dict."
            )
        return cls(role=role, type=type, shortcut=shortcut, is_suspended=is_suspended)

    def to_dict(self):
        data = {}
        data["type"] = JSON_ANY if self.type == self.ANY else self.type
        data["role"] = JSON_ANY if self.role == self.ANY else self.role
        data["shortcut"] = JSON_ANY if self.shortcut == self.ANY else self.shortcut
        if self.is_suspended == self.ANY:
            data["is_suspended"] = JSON_ANY
        elif self.is_suspended is True:
            data["is_suspended"] = JSON_YES
        elif self.is_suspended is False:
            data["is_suspended"] = JSON_NO
        else:
            raise ValueError("Wrong value of 'is_suspended' in membership condition.")
        return data


def choices_for_schema(text_choices):
    choices = [{"label": JSON_ANY, "value": JSON_ANY}]
    for value, label in text_choices.choices:
        choices.append({"label": label, "value": value})
    return choices


MEMBERSHIP_CONDITIONS_SCHEMA = {
    "type": "list",
    "default": [],
    "items": {
        "type": "dict",
        "title": "podmínka členství v týmu",
        "keys": {
            "type": {
                "type": "string",
                "title": "typ týmu",
                "default": JSON_ANY,
                "choices": choices_for_schema(Type),
            },
            "role": {
                "type": "string",
                "title": "role",
                "default": JSON_ANY,
                "choices": choices_for_schema(Role),
            },
            "shortcut": {
                "type": "string",
                "title": "zkratka týmu",
                "default": JSON_ANY,
            },
            "is_suspended": {
                "type": "string",
                "title": "pozastaveno",
                "choices": [
                    {"label": JSON_ANY, "value": JSON_ANY},
                    {"label": "ne", "value": JSON_NO},
                    {"label": "ano", "value": JSON_YES},
                ],
                "default": JSON_ANY,
            },
        },
    },
}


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
    precondition_roles: set = None  # vytvořit až když jsou osoby v roli
    forum_priority: int = 100000  # priorita skupiny ve fóru jako výchozí uživatele
    voting: bool = False  # hlasovací skupina


_auto_group_configs = (
    ####################################
    # celostátní úroveň
    ####################################
    AutoGroupConfig(
        key="cf_clenove",
        team_type=Type.CF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.CF, role=Role.MEMBER, is_suspended=False),
        },
        forum_priority=1000,
        voting=True,
    ),
    AutoGroupConfig(
        key="cf_pozastaveni",
        team_type=Type.CF,
        name_format="Pozastavené členství",
        shortcut_part="pozastaveni",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.CF, role=Role.MEMBER, is_suspended=True),
        },
        forum_priority=1000,
    ),
    AutoGroupConfig(
        key="regp_regp",
        team_type=Type.REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.REGP, role=Role.MEMBER, is_suspended=False),
        },
        forum_priority=2000,
    ),
    AutoGroupConfig(
        key="cen_clenove-regp",
        team_type=Type.CEN,
        name_format="Členové strany a registrovaní příznivci",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.CF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(type=Type.REGP, role=Role.MEMBER, is_suspended=False),
        },
        voting=True,
    ),
    AutoGroupConfig(
        key="party_predsedove-ks",
        team_type=Type.PARTY,
        name_format="Krajští předsedové",
        shortcut_part="predsedove-ks",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.HEAD),
        },
        forum_priority=200,
    ),
    AutoGroupConfig(
        key="party_predsedove-ms",
        team_type=Type.PARTY,
        name_format="Místní předsedové",
        shortcut_part="predsedove-ms",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PMS, role=Role.HEAD),
        },
        forum_priority=210,
    ),
    AutoGroupConfig(
        key="party_clenove-pks",
        team_type=Type.PARTY,
        name_format="Členové PKS",
        shortcut_part="clenove-pks",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.HEAD),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="party_clenove-pms",
        team_type=Type.PARTY,
        name_format="Členové PMS",
        shortcut_part="clenove-pms",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PMS, role=Role.HEAD),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="party_clenove-pos",
        team_type=Type.PARTY,
        name_format="Členové POS",
        shortcut_part="clenove-pos",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.HEAD),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_4),
            MembershipCondition(type=Type.PMS, role=Role.HEAD),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_4),
        },
    ),
    AutoGroupConfig(
        key="party_koks",
        team_type=Type.PARTY,
        name_format="Koordinátoři",
        shortcut_part="koks",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KOKS, role=Role.MEMBER),
            MembershipCondition(type=Type.DEPARTMENT, shortcut="PO", role=Role.HEAD),
            MembershipCondition(
                type=Type.DEPARTMENT, shortcut="PO", role=Role.DEPUTY_1
            ),
            MembershipCondition(type=Type.DEPARTMENT, shortcut="PO", role=Role.MEMBER),
        },
    ),
    ####################################
    # krajská úroveň
    ####################################
    AutoGroupConfig(
        key="kf_clenove",
        team_type=Type.KF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=600,
        voting=True,
    ),
    AutoGroupConfig(
        key="kf_hostujici",
        team_type=Type.KF,
        name_format="{team_name} hostující",
        shortcut_part="hostujici",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=700,
    ),
    AutoGroupConfig(
        key="kf_bez-hostujicich",
        team_type=Type.KF,
        name_format="{team_name} bez hostujících",
        shortcut_part="bez-hostujicich",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KF, role=Role.MEMBER, is_suspended=False),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=700,
        voting=True,
    ),
    AutoGroupConfig(
        key="ks_regp_regp",
        team_type=Type.KS_REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(
                type=Type.KS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.KS_REGP, role=Role.MEMBER, is_suspended=False
            ),
            MembershipCondition(type=Type.KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=1600,
    ),
    AutoGroupConfig(
        key="ks_clenove-regp",
        team_type=Type.KS,
        name_format="{team_name} členové a RegP",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
            MembershipCondition(
                type=Type.KS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        voting=True,
    ),
    AutoGroupConfig(
        key="ks_clenove-bez-hostujicich-regp",
        team_type=Type.KS,
        name_format="{team_name} členové bez hostujících a RegP",
        shortcut_part="clenove-bez-hostujicich-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.KS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.KF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        voting=True,
    ),
    AutoGroupConfig(
        key="pks_clenove",
        team_type=Type.PKS,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.HEAD),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_4),
        },
        forum_priority=220,
    ),
    AutoGroupConfig(
        key="pks_asistenti",
        team_type=Type.PKS,
        name_format="{team_name} asistenti",
        shortcut_part="asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.ASSISTANT),
        },
        precondition_roles={
            MembershipCondition(type=Type.PKS, role=Role.ASSISTANT),
        },
    ),
    AutoGroupConfig(
        key="pks_clenove-asistenti",
        team_type=Type.PKS,
        name_format="{team_name} členové a asistenti",
        shortcut_part="clenove-asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PKS, role=Role.HEAD),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PKS, role=Role.DEPUTY_4),
            MembershipCondition(type=Type.PKS, role=Role.ASSISTANT),
        },
        precondition_roles={
            MembershipCondition(type=Type.PKS, role=Role.ASSISTANT),
        },
    ),
    AutoGroupConfig(
        key="ks_koks",
        team_type=Type.KOKS,
        name_format="{team_name}",
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.KOKS, role=Role.MEMBER),
        },
        forum_priority=280,
    ),
    ####################################
    # místní úroveň
    ####################################
    AutoGroupConfig(
        key="mf_clenove",
        team_type=Type.MF,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=300,
        voting=True,
    ),
    AutoGroupConfig(
        key="mf_hostujici",
        team_type=Type.MF,
        name_format="{team_name} hostující",
        shortcut_part="hostujici",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=400,
    ),
    AutoGroupConfig(
        key="mf_bez-hostujicich",
        team_type=Type.MF,
        name_format="{team_name} bez hostujících",
        shortcut_part="bez-hostujicich",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.MF, role=Role.MEMBER, is_suspended=False),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=400,
        voting=True,
    ),
    AutoGroupConfig(
        key="ms_regp_regp",
        team_type=Type.MS_REGP,
        shortcut_part="",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(
                type=Type.MS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.MS_REGP, role=Role.MEMBER, is_suspended=False
            ),
            MembershipCondition(type=Type.MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        forum_priority=1300,
    ),
    AutoGroupConfig(
        key="ms_clenove-regp",
        team_type=Type.MS,
        name_format="{team_name} členové a RegP",
        shortcut_part="clenove-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
            MembershipCondition(
                type=Type.MS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        voting=True,
    ),
    AutoGroupConfig(
        key="ms_clenove-bez-hostujicich-regp",
        team_type=Type.MS,
        name_format="{team_name} členové bez hostujících a RegP",
        shortcut_part="clenove-bez-hostujicich-regp",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.MF, role=Role.MEMBER, is_suspended=False),
            MembershipCondition(
                type=Type.MS_REGP, role=Role.MEMBER, is_suspended=False
            ),
        },
        precondition_roles={
            MembershipCondition(
                type=Type.MF, role=Role.GUEST_MEMBER, is_suspended=False
            ),
        },
        voting=True,
    ),
    AutoGroupConfig(
        key="pms_clenove",
        team_type=Type.PMS,
        shortcut_part="clenove",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PMS, role=Role.HEAD),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_4),
        },
        forum_priority=230,
    ),
    AutoGroupConfig(
        key="pms_asistenti",
        team_type=Type.PMS,
        name_format="{team_name} asistenti",
        shortcut_part="asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PMS, role=Role.ASSISTANT),
        },
        precondition_roles={
            MembershipCondition(type=Type.PMS, role=Role.ASSISTANT),
        },
    ),
    AutoGroupConfig(
        key="pms_clenove-asistenti",
        team_type=Type.PMS,
        name_format="{team_name} členové a asistenti",
        shortcut_part="clenove-asistenti",
        management=Management.AUTO,
        bound_roles={
            MembershipCondition(type=Type.PMS, role=Role.HEAD),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_1),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_2),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_3),
            MembershipCondition(type=Type.PMS, role=Role.DEPUTY_4),
            MembershipCondition(type=Type.PMS, role=Role.ASSISTANT),
        },
        precondition_roles={
            MembershipCondition(type=Type.PMS, role=Role.ASSISTANT),
        },
    ),
)

# check that group keys are unique
assert len(_auto_group_configs) == len(set(c.key for c in _auto_group_configs))

AUTO_GROUP_CONFIGS = {
    auto_config.key: auto_config for auto_config in _auto_group_configs
}
