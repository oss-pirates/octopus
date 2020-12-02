from django.db import models

from people.models import Person


class Team(models.Model):
    """
    Model reprezentující Tým v organizační struktuře.
    """

    ROOT = "root"
    REGION = "region"
    DISTRICT = "district"

    LEVEL_CHOICES = (
        (ROOT, "celostátní"),
        (REGION, "krajská"),
        (DISTRICT, "místní"),
    )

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

    ROOT_TYPES = (PARTY, CF, RP, RV, JRV, KK, RK, DEPARTMENT, COMMISSION, VS, VV, TEAM)

    # typy na krajské úrovni
    KS = "ks"
    KF = "kf"
    PKS = "pks"
    REGP = "regp"
    KS_DEPARTMENT = "ks_department"
    KS_COMMISSION = "ks_commission"
    KS_VS = "ks_vs"
    KS_VV = "ks_vv"
    KS_VK = "ks_vk"
    KS_TEAM = "ks_team"

    REGION_TYPES = (
        KS,
        KF,
        PKS,
        REGP,
        KS_DEPARTMENT,
        KS_COMMISSION,
        KS_VS,
        KS_VV,
        KS_VK,
        KS_TEAM,
    )

    # typy na místní úrovni
    MS = "ms"
    MF = "mf"
    PMS = "pms"
    MS_VS = "ms_vs"
    MS_VV = "ms_vv"
    MS_VK = "ms_vk"
    MS_TEAM = "ms_team"

    DISTRICT_TYPES = (MS, MF, PMS, MS_VS, MS_VV, MS_VK, MS_TEAM)

    TYPE_CHOICES = (
        # celostátní úroveň
        (PARTY, "(ce) strana"),
        (CF, "(ce) celostátní fórum"),
        (RP, "(ce) republikové předsednictvo"),
        (RV, "(ce) republikový výbor"),
        (JRV, "(ce) jednatelé"),
        (KK, "(ce) kontrolní komise"),
        (RK, "(ce) rozhodčí komise"),
        (DEPARTMENT, "(ce) odbor"),
        (COMMISSION, "(ce) komise"),
        (VS, "(ce) volební štáb"),
        (VV, "(ce) volební výbor"),
        (TEAM, "(ce) tým"),
        # krajská úroveň
        (KS, "(ks) krajské sdružení"),
        (KF, "(ks) krajské fórum"),
        (PKS, "(ks) předsednictvo"),
        (REGP, "(ks) registrovaní příznivci"),
        (KS_DEPARTMENT, "(ks) krajský odbor"),
        (KS_COMMISSION, "(ks) krajská komise"),
        (KS_VS, "(ks) volební štáb"),
        (KS_VV, "(ks) volební výbor"),
        (KS_VK, "(ks) volební komise"),
        (KS_TEAM, "(ks) tým"),
        # místní úroveň
        (MS, "(ms) místní sdružení"),
        (MF, "(ms) místní fórum"),
        (PMS, "(ms) předsednictvo"),
        (MS_VS, "(ms) volební štáb"),
        (MS_VV, "(ms) volební výbor"),
        (MS_VK, "(ms) volební komise"),
        (MS_TEAM, "(ms) tým"),
    )

    parent = models.ForeignKey(
        "self",
        verbose_name="nadřazený tým",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
    )
    type = models.CharField(
        "typ", max_length=20, choices=TYPE_CHOICES, default=TEAM, db_index=True
    )
    level = models.CharField(
        "úroveň", max_length=10, choices=LEVEL_CHOICES, db_index=True
    )
    name = models.CharField("název", max_length=255)
    members = models.ManyToManyField(Person, through="TeamMembership")
    people_db_id = models.IntegerField(
        "ID v databázi People", unique=True, null=True, blank=True
    )

    class Meta:
        verbose_name = "tým"
        verbose_name_plural = "týmy"
        ordering = ("name",)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.type in Team.ROOT_TYPES:
            self.level = Team.ROOT
        elif self.type in Team.REGION_TYPES:
            self.level = Team.REGION
        elif self.type in Team.DISTRICT_TYPES:
            self.level = Team.DISTRICT

        super().save(*args, **kwargs)


class TeamMembership(models.Model):
    MEMBER = "member"
    HEAD = "vedoucí"
    ROLE_CHOICES = (
        (MEMBER, "člen"),
        (HEAD, "vedoucí"),
    )

    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    team = models.ForeignKey(Team, on_delete=models.CASCADE)
    role = models.CharField("role", max_length=30, choices=ROLE_CHOICES, db_index=True)

    class Meta:
        verbose_name = "členství v tým"
        verbose_name_plural = "členství v týmech"
        unique_together = (("person", "team", "role"),)

    def __str__(self):
        return f"TM {self.id}: {self.person} - {self.role} - {self.team}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.team.type in [Team.KF, Team.REGP]:
            self.person.region = self.team.parent
            self.person.save_without_historical_record()
        elif self.team.type in Team.MF:
            self.person.district = self.team.parent
            self.person.save_without_historical_record()
