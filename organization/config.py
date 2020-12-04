from dataclasses import dataclass

# definice úrovní
ROOT = "root"
REGION = "region"
DISTRICT = "district"

# typy na celostátní úrovni
PARTY = "party"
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


@dataclass
class TeamTypeConfig:
    """
    Konfigurace typu týmu.

    singleton = v rámci nadřazeného týmu může existovat jen jednou
    """

    type: str
    name: str
    level: str
    subtypes: tuple
    singleton: bool = False


TYPE_CONFIGS = {
    team_config.type: team_config
    for team_config in (
        ####################################
        # celostátní úroveň
        ####################################
        TeamTypeConfig(
            type=PARTY,
            name="(ce) strana",
            level=ROOT,
            subtypes=(KS, CF, TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=CF,
            name="(ce) CF",
            level=ROOT,
            subtypes=(
                RP,
                RV,
                KK,
                RK,
                DEPARTMENT,
                COMMISSION,
                TEAM,
            ),
            singleton=True,
        ),
        TeamTypeConfig(
            type=RP,
            name="(ce) RP",
            level=ROOT,
            subtypes=(VS, VV, TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=RV,
            name="(ce) RV",
            level=ROOT,
            subtypes=(JRV, TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=JRV,
            name="(ce) JRV",
            level=ROOT,
            subtypes=tuple(),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KK,
            name="(ce) KK",
            level=ROOT,
            subtypes=(TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=RK,
            name="(ce) RK",
            level=ROOT,
            subtypes=(TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=DEPARTMENT,
            name="(ce) odbor",
            level=ROOT,
            subtypes=(TEAM,),
        ),
        TeamTypeConfig(
            type=COMMISSION,
            name="(ce) komise",
            level=ROOT,
            subtypes=(TEAM,),
        ),
        TeamTypeConfig(
            type=VS,
            name="(ce) volební štáb",
            level=ROOT,
            subtypes=(TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=VV,
            name="(ce) volební výbor",
            level=ROOT,
            subtypes=(TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=TEAM,
            name="(ce) tým",
            level=ROOT,
            subtypes=(TEAM,),
        ),
        ####################################
        # krajská úroveň
        ####################################
        TeamTypeConfig(
            type=KS,
            name="(ks) KS",
            level=REGION,
            subtypes=(MS, KF, KS_REGP, KOKS, KS_TEAM),
        ),
        TeamTypeConfig(
            type=KF,
            name="(ks) KF",
            level=REGION,
            subtypes=(PKS, KS_DEPARTMENT, KS_COMMISSION, KS_TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=PKS,
            name="(ks) PKS",
            level=REGION,
            subtypes=(KS_VS, KS_VK, KS_VV, KS_TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KS_REGP,
            name="(ks) registrovaní příznivci",
            level=REGION,
            subtypes=tuple(),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KOKS,
            name="(ks) koordinátoři",
            level=REGION,
            subtypes=(KS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KS_DEPARTMENT,
            name="(ks) krajský odbor",
            level=REGION,
            subtypes=(KS_TEAM,),
        ),
        TeamTypeConfig(
            type=KS_COMMISSION,
            name="(ks) krajská komise",
            level=REGION,
            subtypes=(KS_TEAM,),
        ),
        TeamTypeConfig(
            type=KS_VS,
            name="(ks) volební štáb",
            level=REGION,
            subtypes=(KS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KS_VV,
            name="(ks) volební výbor",
            level=REGION,
            subtypes=(KS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KS_VK,
            name="(ks) volební komise",
            level=REGION,
            subtypes=(KS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=KS_TEAM,
            name="(ks) tým",
            level=REGION,
            subtypes=(KS_TEAM,),
        ),
        ####################################
        # místní úroveň
        ####################################
        TeamTypeConfig(
            type=MS,
            name="(ms) MS",
            level=DISTRICT,
            subtypes=(MF, MS_REGP, MS_TEAM),
        ),
        TeamTypeConfig(
            type=MF,
            name="(ms) MF",
            level=DISTRICT,
            subtypes=(PMS, MS_TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=PMS,
            name="(ms) PMS",
            level=DISTRICT,
            subtypes=(MS_VS, MS_VV, MS_VK, MS_TEAM),
            singleton=True,
        ),
        TeamTypeConfig(
            type=MS_REGP,
            name="(ms) registrovaní příznivci",
            level=DISTRICT,
            subtypes=tuple(),
            singleton=True,
        ),
        TeamTypeConfig(
            type=MS_VS,
            name="(ms) volební štáb",
            level=DISTRICT,
            subtypes=(MS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=MS_VV,
            name="(ms) volební výbor",
            level=DISTRICT,
            subtypes=(MS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=MS_VK,
            name="(ms) volební komise",
            level=DISTRICT,
            subtypes=(MS_TEAM,),
            singleton=True,
        ),
        TeamTypeConfig(
            type=MS_TEAM,
            name="(ms) tým",
            level=DISTRICT,
            subtypes=(MS_TEAM,),
        ),
    )
}


ROOT_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == ROOT)
REGION_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == REGION)
DISTRICT_TYPES = tuple(t for t, c in TYPE_CONFIGS.items() if c.level == DISTRICT)
