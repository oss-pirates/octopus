import re
from collections import defaultdict
from dataclasses import dataclass

from django.db.models import Q, TextChoices

TERMINATED_GROUP_NAME_PREFIX = "[zrušeno]"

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
    KAS = "kas", "(ce) kancelář"
    VS = "vs", "(ce) volební štáb"
    VV = "vv", "(ce) volební výbor"
    REGP = "regp", "(ce) registrovaní příznivci"
    CLUB = "club", "(ce) klub"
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
    KS_CLUB = "ks_club", "(ks) klub"
    KS_TEAM = "ks_team", "(ks) tým"

    # typy na místní úrovni
    MS = "ms", "(ms) MS"
    MF = "mf", "(ms) MF"
    PMS = "pms", "(ms) PMS"
    MS_REGP = "ms_regp", "(ms) registrovaní příznivci"
    MS_VS = "ms_vs", "(ms) volební štáb"
    MS_VV = "ms_vv", "(ms) volební výbor"
    MS_VK = "ms_vk", "(ms) volební komise"
    MS_CLUB = "ms_club", "(ms) klub"
    MS_TEAM = "ms_team", "(ms) tým"


# role v týmu
class Role(TextChoices):
    MEMBER = "member", "člen"
    GUEST_MEMBER = "guest_member", "spolupracovník / hostující člen"
    HEAD = "head", "předseda / vedoucí"
    DEPUTY_1 = "deputy_1", "1. místopředseda / zástupce vedoucího"
    DEPUTY_2 = "deputy_2", "2. místopředseda"
    DEPUTY_3 = "deputy_3", "3. místopředseda"
    DEPUTY_4 = "deputy_4", "4. místopředseda"
    ASSISTANT = "assistant", "asistent"
    CF_REPRESENTATIVE = "cf_representative", "zástupce CF"
    KF_REPRESENTATIVE = "kf_representative", "zástupce zastupitelů"
    CONTRACTOR = "contractor", "dodavatel"


# role s tituly do konfigurace týmů
roles_member_only = {Role.MEMBER: ("člen/ka", "člen", "členka")}
roles_team = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("vedoucí", "vedoucí", "vedoucí"),
    Role.DEPUTY_1: (
        "zástupce/kyně vedoucího",
        "zástupce vedoucího",
        "zástupkyně vedoucího",
    ),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
    Role.GUEST_MEMBER: ("spolupracovník/nice", "spolupracovník", "spolupracovnice"),
    Role.CONTRACTOR: ("dodavatel/ka", "dodavatel", "dodavatelka"),
}
roles_forum = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.GUEST_MEMBER: ("hostující člen/ka", "hostující člen", "hostující členka"),
}
roles_presidium = {
    Role.HEAD: ("předseda/kyně", "předseda", "předsedkyně"),
    Role.DEPUTY_1: (
        "1. místopředseda/kyně",
        "1. místopředseda",
        "1. místopředsedkyně",
    ),
    Role.DEPUTY_2: (
        "2. místopředseda/kyně",
        "2. místopředseda",
        "2. místopředsedkyně",
    ),
    Role.DEPUTY_3: (
        "3. místopředseda/kyně",
        "3. místopředseda",
        "3. místopředsedkyně",
    ),
    Role.DEPUTY_4: (
        "4. místopředseda/kyně",
        "4. místopředseda",
        "4. místopředsedkyně",
    ),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
}
roles_commission = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("předseda/kyně", "předseda", "předsedkyně"),
    Role.DEPUTY_1: ("místopředseda/kyně", "místopředseda", "místopředsedkyně"),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
}
roles_department = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("vedoucí", "vedoucí", "vedoucí"),
    Role.DEPUTY_1: (
        "zástupce/kyně vedoucího",
        "zástupce vedoucího",
        "zástupkyně vedoucího",
    ),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
    Role.CONTRACTOR: ("dodavatel/ka", "dodavatel", "dodavatelka"),
    Role.GUEST_MEMBER: ("spolupracovník/nice", "spolupracovník", "spolupracovnice"),
}
roles_kas = roles_department
roles_regp = {Role.MEMBER: ("příznivec/kyně", "příznivec", "příznivkyně")}
roles_vs = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("volební manažer/ka", "volební manažer", "volební manažerka"),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
    Role.GUEST_MEMBER: ("spolupracovník/nice", "spolupracovník", "spolupracovnice"),
}
roles_vv = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("předseda/kyně", "předseda", "předsedkyně"),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
    Role.GUEST_MEMBER: ("host", "host", "host"),
}
roles_rv = {
    Role.CF_REPRESENTATIVE: (
        "zástupce/kyně celostátního fóra",
        "zástupce celostátního fóra",
        "zástupkyně celostátního fóra",
    ),
    Role.KF_REPRESENTATIVE: (
        "zástupce/kyně zastupitelů",
        "zástupce zastupitelů",
        "zástupkyně zastupitelů",
    ),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
}
roles_jrv = {
    Role.MEMBER: ("jednatel/ka", "jednatel", "jednatelka"),
    Role.HEAD: ("vedoucí jednatel/ka", "vedoucí jednatel", "vedoucí jednatelka"),
}
roles_koks = {Role.MEMBER: ("koordinátor/ka", "koordinátor", "koordinátorka")}
roles_club = {
    Role.MEMBER: ("člen/ka", "člen", "členka"),
    Role.HEAD: ("předseda/kyně", "předseda", "předsedkyně"),
    Role.ASSISTANT: ("asistent/ka", "asistent", "asistentka"),
    Role.CONTRACTOR: ("dodavatel/ka", "dodavatel", "dodavatelka"),
    Role.GUEST_MEMBER: ("spolupracovník/nice", "spolupracovník", "spolupracovnice"),
}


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
    restricted_edit: bool = False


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
            restricted_edit=True,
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
                Type.KAS,
                Type.CLUB,
                Type.TEAM,
            ),
            is_singleton=True,
            shortcut_part="CEN",
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.RV,
            name=Type.RV.label,
            level=Level.ROOT,
            subtypes=(Type.JRV, Type.TEAM),
            is_singleton=True,
            shortcut_part="RV",
            expected_end=True,
            roles=roles_rv,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.JRV,
            name=Type.JRV.label,
            level=Level.ROOT,
            is_singleton=True,
            shortcut_part="JRV",
            expected_end=True,
            roles=roles_jrv,
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.DEPARTMENT,
            name=Type.DEPARTMENT.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            expected_end=True,
            roles=roles_department,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.COMMISSION,
            name=Type.COMMISSION.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            expected_end=True,
            roles=roles_commission,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KAS,
            name=Type.KAS.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="KaS",
            roles=roles_kas,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.VS,
            name=Type.VS.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="CVS",
            roles=roles_vs,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.VV,
            name=Type.VV.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_vv,
            restricted_edit=True,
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
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.CLUB,
            name=Type.CLUB.label,
            level=Level.ROOT,
            subtypes=(Type.TEAM,),
            roles=roles_club,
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
                Type.KS_CLUB,
                Type.KS_TEAM,
                Type.MS_CLUB,
            ),
            name_prefix="KS ",
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KOKS,
            name=Type.KOKS.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="KoKS",
            roles=roles_koks,
            name_prefix="KoKS ",
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_DEPARTMENT,
            name=Type.KS_DEPARTMENT.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            expected_end=True,
            roles=roles_team,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_COMMISSION,
            name=Type.KS_COMMISSION.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            expected_end=True,
            roles=roles_commission,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_VS,
            name=Type.KS_VS.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_VV,
            name=Type.KS_VV.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_vv,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_VK,
            name=Type.KS_VK.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.KS_CLUB,
            name=Type.KS_CLUB.label,
            level=Level.REGION,
            subtypes=(Type.KS_TEAM,),
            roles=roles_club,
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
            subtypes=(Type.MF, Type.MS_REGP, Type.PMS, Type.MS_CLUB, Type.MS_TEAM),
            name_prefix="MS ",
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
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
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.MS_VS,
            name=Type.MS_VS.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VS",
            roles=roles_vs,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.MS_VV,
            name=Type.MS_VV.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VV",
            roles=roles_vv,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.MS_VK,
            name=Type.MS_VK.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            is_singleton=True,
            shortcut_part="VK",
            roles=roles_member_only,
            restricted_edit=True,
        ),
        TeamTypeConfig(
            type=Type.MS_CLUB,
            name=Type.MS_CLUB.label,
            level=Level.DISTRICT,
            subtypes=(Type.MS_TEAM,),
            roles=roles_club,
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


# schema pro zakládací listiny týmu apod.
DOCUMENTS_SCHEMA = {
    "type": "list",
    "default": [],
    "items": {
        "type": "dict",
        "title": "odkaz",
        "keys": {
            "name": {
                "type": "string",
                "title": "název",
            },
            "url": {
                "type": "string",
                "title": "URL",
            },
        },
    },
}


###############################################################################
# Konfigurace Skupin

TEAM_NAME_PLACEHOLDER = "{team_name}"
TEAM_SHORTCUT_PLACEHOLDER = "{team_shortcut}"
REGION_NAME_PLACEHOLDER = "{region_name}"
REGION_SHORTCUT_PLACEHOLDER = "{region_shortcut}"
DISTRICT_NAME_PLACEHOLDER = "{district_name}"
DISTRICT_SHORTCUT_PLACEHOLDER = "{district_shortcut}"

JSON_ANY = "*"
JSON_YES = "yes"
JSON_NO = "no"


# správa skupiny
class Management(TextChoices):
    AUTO = "auto", "automatická"
    SEMIAUTO = "semiauto", "kombinovaná"
    MANUAL = "manual", "manuální"
    FORUM = "forum", "fórum"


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


###############################################################################
# Podmínka členství


@dataclass(frozen=True)
class MembershipCondition:
    """Podmínka členství v týmu."""

    ANY = None

    role: str = ANY  # TeamMembership.role
    type: str = ANY  # Team.type
    shortcut: str = ANY  # Team.shortcut
    is_suspended: bool = ANY  # TeamMembership.is_suspended

    def __post_init__(self):
        if (
            self.role is self.ANY
            and self.type is self.ANY
            and self.shortcut is self.ANY
        ):
            raise ValueError(
                "Define at least one of `role`, `type` or `shortcut` for MembershipCondition."
            )

    def __eq__(self, other):
        if (self.type is self.ANY and other.shortcut is self.ANY) or (
            self.shortcut is self.ANY and other.type is self.ANY
        ):
            raise ValueError(
                f"I'm not a wizard! Type and shortcut conditions mismatch for {self} and {other}"
            )

        if self.role is self.ANY or other.role is self.ANY:
            same_role = True
        else:
            same_role = self.role == other.role

        if self.type is self.ANY or other.type is self.ANY:
            same_type = True
        else:
            same_type = self.type == other.type

        if self.shortcut is self.ANY or other.shortcut is self.ANY:
            same_shortcut = True
        else:
            same_shortcut = (
                re.fullmatch(self.shortcut, other.shortcut) is not None
                or re.fullmatch(other.shortcut, self.shortcut) is not None
            )

        if self.is_suspended is self.ANY or other.is_suspended is self.ANY:
            same_suspended = True
        else:
            same_suspended = self.is_suspended == other.is_suspended

        return all((same_role, same_type, same_shortcut, same_suspended))

    def as_q(self):
        # tohle je hrozně cool!
        params = {}
        if self.role is not self.ANY:
            params["role"] = self.role
        if self.type is not self.ANY:
            params["team__type"] = self.type
        if self.shortcut is not self.ANY:
            shortcut = self.shortcut
            if not shortcut.startswith("^"):
                shortcut = f"^{shortcut}"
            if not shortcut.endswith("$"):
                shortcut = f"{shortcut}$"
            params["team__shortcut__regex"] = shortcut
        if self.is_suspended is not self.ANY:
            params["is_suspended"] = self.is_suspended
        return Q(**params)

    @classmethod
    def from_dict(cls, data):
        type = data["type"].strip()
        if type == JSON_ANY:
            type = cls.ANY

        role = data["role"].strip()
        if role == JSON_ANY:
            role = cls.ANY

        shortcut = data["shortcut"].strip()
        if shortcut == JSON_ANY:
            shortcut = cls.ANY

        is_suspended = data["is_suspended"].strip()
        if is_suspended == JSON_ANY:
            is_suspended = cls.ANY
        elif is_suspended == JSON_YES:
            is_suspended = True
        elif is_suspended == JSON_NO:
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

    def print_role(self):
        if self.role == self.ANY:
            return JSON_ANY
        if self.type != self.ANY:
            return TYPE_CONFIGS[self.type].roles[self.role][0]
        return Role(self.role)

    def print_type(self):
        if self.type == self.ANY:
            return JSON_ANY
        return TYPE_CONFIGS[self.type].name

    def print_shortcut(self):
        if self.shortcut == self.ANY:
            return JSON_ANY
        return self.shortcut

    def print_is_suspended(self):
        if self.is_suspended == self.ANY:
            return JSON_ANY
        if self.is_suspended is True:
            return "ano"
        if self.is_suspended is False:
            return "ne"


# zvláštní auto skupiny
CONTACT_BY_KOKS_SYSTEM_IDENTIFIER = "contact-by-koks"
PIR_CONTACT_BY_KOKS_NAME = "Osoby lze kontaktovat - zapojení"
PIR_CONTACT_BY_KOKS_SHORTCUT = "pir_contact-by-koks"
PIR_CONTACT_BY_KOKS_TEAM_SHORTCUT = "PIR"
KS_CONTACT_BY_KOKS_NAME = "KS {team_shortcut} osoby lze kontaktovat - zapojení"
KS_CONTACT_BY_KOKS_SHORTCUT = "{team_shortcut}_contact-by-koks"
MS_CONTACT_BY_KOKS_NAME = "MS {team_shortcut} osoby lze kontaktovat - zapojení"
MS_CONTACT_BY_KOKS_SHORTCUT = "{team_shortcut}_contact-by-koks"

CANDIDATES_GROUP_SYSTEM_IDENTIFIER = "candidates"
CANDIDATES_GROUP_SHORTCUT = "candidates"
CANDIDATES_GROUP_NAME = "Kandidáti {election_name} {election_year}"
CANDIDATED_GROUP_MAIN_TEAM_SHORTCUT = "PIR"
