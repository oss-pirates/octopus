import math
from functools import cached_property
from operator import attrgetter

from dateutil.relativedelta import relativedelta
from django.contrib import admin
from django.contrib.contenttypes.fields import GenericRelation
from django.contrib.postgres.lookups import Unaccent
from django.db import models
from django.db.models.signals import m2m_changed
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from simple_history.models import HistoricalRecords
from unidecode import unidecode

from comments.models import Comment
from octopus.utils import (
    bool_icon,
    bool_icon_alt,
    bool_icon_dimmed,
    bool_icon_optional,
    format_red,
)
from organization.autogroups import (
    add_candidate_to_candidates_groups,
    remove_candidate_from_candidates_groups,
)
from organization.models import Team, TeamMembership
from people.models import Person
from people.utils import make_name
from shared.storage import protected_media_storage

from .config import INDEPENDENT_PARTY_SHORTCUT, PIRATES_PARTY_SHORTCUT
from .managers import ElectionPartyQuerySet
from .utils import (
    coalition_contract_file_path,
    declaration_file_path,
    extra_file_path,
    municipality_verification_file_path,
)


class Election(models.Model):
    """
    Model reprezentující volby.
    """

    class Type(models.TextChoices):
        SENATE = "senate", "Senát"
        PARLIMENT = "parliment", "Poslanecká sněmovna"
        EUROPEAN = "european", "Evropský parlament"
        REGIONAL = "regional", "Zastupitelstva krajů"
        MUNICIPAL = "municipal", "Zastupitelstva obcí"
        PRESIDENT = "president", "Prezident republiky"

    TYPE_DISPLAY_SHORT = {
        Type.SENATE: "Senát",
        Type.PARLIMENT: "PSP",
        Type.EUROPEAN: "EP",
        Type.REGIONAL: "Kraj",
        Type.MUNICIPAL: "Obec",
        Type.PRESIDENT: "Prezident",
    }

    type = models.CharField(
        "druh voleb", max_length=10, choices=Type.choices, db_index=True
    )
    year = models.IntegerField("rok")
    is_actual = models.BooleanField("aktuální", default=True)
    is_declaration_ready = models.BooleanField(
        "prohlášení kandidáta připraveno",
        default=False,
        help_text="Pokud je připraveno, umožní se kandidátům tisk a nahrátí scanu prohlášení kandidáta.",
    )

    announced_date = models.DateField(
        "vyhlášení voleb",
        null=True,
        blank=True,
        help_text="Z rozhodnutí prezidenta. Začátek kampaně.",
    )
    candidates_deadline = models.DateTimeField(
        "podání kandidátky",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle zákona.",
    )
    candidate_cancel_deadline = models.DateTimeField(
        "odvolání kandidáta",
        null=True,
        blank=True,
        help_text="Nejzašší temín dle zákona. 48h před začátkem hlasování.",
    )
    ovk_deadline = models.DateTimeField(
        "nominace do OVK",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle zákona.",
    )

    our_ovk_deadline = models.DateField(
        "naše nominace do OVK",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle našich rozhodnutí.",
    )
    our_candidates_deadline = models.DateField(
        "předložení kandidátky a programu",
        null=True,
        blank=True,
        help_text="Nejzašší termín pro předložení kandidátní listiny a programu k volebnímu dohledu RV.",
    )
    primary_elections_deadline = models.DateField(
        "dokončení primárních voleb",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle VŘ.",
    )
    coalition_intention_deadline = models.DateField(
        "oznámení záměru jednat o volební spolupráci",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle VŘ.",
    )
    coalition_signing_deadline = models.DateField(
        "uzavření smlouvy o volební spolupráci",
        null=True,
        blank=True,
        help_text="Nejzašší termín dle VŘ.",
    )

    first_round_start = models.DateTimeField("začátek hlasování", null=True, blank=True)
    first_round_end = models.DateTimeField("konec hlasování", null=True, blank=True)
    second_round_start = models.DateTimeField(
        "začátek hlasování 2. kola", null=True, blank=True
    )
    second_round_end = models.DateTimeField(
        "konec hlasování 2. kola", null=True, blank=True
    )

    common_program_url = models.URLField(
        "odkaz na společný volební program", null=True, blank=True
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "volby"
        verbose_name_plural = "volby"
        unique_together = (("type", "year"),)
        ordering = ("-year", "type")

    def __str__(self):
        return f"{self.get_type_display()} {self.year}"

    @property
    def short_name(self):
        return f"{self.TYPE_DISPLAY_SHORT[self.type]}&nbsp;{self.year}"

    def save(self, *args, **kwargs):
        if self.first_round_start:
            self.candidates_deadline = self.first_round_start - relativedelta(
                days=66, hour=16
            )
            self.candidate_cancel_deadline = self.first_round_start - relativedelta(
                hours=48
            )
            self.ovk_deadline = self.first_round_start - relativedelta(days=30, hour=16)

        if self.candidates_deadline:
            self.coalition_intention_deadline = (
                self.candidates_deadline - relativedelta(months=2)
            )
            self.coalition_signing_deadline = self.candidates_deadline - relativedelta(
                weeks=6
            )
            self.primary_elections_deadline = self.candidates_deadline - relativedelta(
                months=1
            )
            self.our_candidates_deadline = self.candidates_deadline - relativedelta(
                weeks=3
            )

        super().save(*args, **kwargs)

        if not self.is_actual:
            for candidates_list in self.candidateslist_set.filter(is_frozen=False):
                candidates_list.is_frozen = True
                candidates_list.save()

    @admin.display(description="volby")
    def change_link(self):
        url = reverse("admin:elections_election_change", args=(self.id,))
        return format_html('<a href="{}">{}</a>', url, self)

    @admin.display(description="odkaz na společný volební program")
    def common_program_url_link(self):
        if self.common_program_url:
            return format_html(
                '<a href="{}">{}</a>', self.common_program_url, self.common_program_url
            )
        return "-"


class ElectionParty(models.Model):
    """
    Model reprezentující politické strany a hnutí.
    """

    name = models.CharField("název", max_length=255)
    shortcut = models.CharField("zkratka", max_length=255)
    mvcr_id = models.CharField("registrační číslo MVČR", max_length=255, null=True)
    can_nominate = models.BooleanField("je navrhující strana či hnutí", default=True)
    can_affiliate = models.BooleanField("je politická příslušnost", default=True)
    order = models.IntegerField("pořadí", default=100)
    is_terminated = models.BooleanField("zrušená či přejmenovaná", default=False)
    is_blocked = models.BooleanField("zakázaná spolupráce", default=False)

    objects = ElectionPartyQuerySet.as_manager()

    class Meta:
        verbose_name = "strany a hnutí"
        verbose_name_plural = "strany a hnutí"
        ordering = ("order", Unaccent("shortcut"))
        constraints = [
            models.UniqueConstraint(
                fields=["name"],
                condition=models.Q(is_terminated=False),
                name="unique_live_name",
            ),
            models.UniqueConstraint(
                fields=["shortcut"],
                condition=models.Q(is_terminated=False),
                name="unique_live_shortcut",
            ),
        ]

    def __str__(self):
        return f"{self.shortcut} - {self.name}"

    @admin.display(description="zrušená či přejmenovaná", ordering="is_terminated")
    def is_terminated_alt(self):
        return bool_icon_alt(self.is_terminated)

    @admin.display(description="zakázaná spolupráce", ordering="is_blocked")
    def is_blocked_alt(self):
        return bool_icon_alt(self.is_blocked)


class CandidatesList(models.Model):
    """
    Model reprezentující kandidátní listinu.
    """

    class Type(models.TextChoices):
        SOLO = "solo", "samostatná kandidátní listina"
        COALITION = "coalition", "koaliční kandidátní listina"
        INDEPENDENT = "independent", "nezávislý kandidát"

    TYPE_DISPLAY_SHORT = {
        Type.SOLO: "samostatná",
        Type.COALITION: "koaliční",
        Type.INDEPENDENT: "nezávislý",
    }

    election = models.ForeignKey(
        Election, on_delete=models.PROTECT, verbose_name="volby"
    )
    type = models.CharField(
        "typ listiny", max_length=25, choices=Type.choices, db_index=True
    )
    location = models.CharField(
        "místo",
        max_length=255,
        null=True,
        blank=True,
        help_text="název kraje, obce, senátního obvodu, apod.",
    )
    elected_num = models.PositiveIntegerField("volených míst")
    substitutes_num = models.PositiveIntegerField(
        "kandidáti navíc",
        default=0,
        help_text="Zákon v některých volbách umožňuje úvést na kandidátní listinu více kandidátů, než je počet volených míst.",
    )
    extended_head_num = models.PositiveIntegerField(
        "zvýšený počet čela",
        blank=True,
        null=True,
        help_text="Zadejte pouze pokud fórum rozhodlo o zvýšení počtu čelních kandidátů.",
    )
    team = models.ForeignKey(
        Team,
        verbose_name="oblastní sdružení",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        help_text="sdružení (fórum) sestavující kandidátní listinu",
    )
    is_frozen = models.BooleanField("dokončená", default=False)
    parties = models.ManyToManyField(
        ElectionParty,
        verbose_name="navrhující strany a hnutí",
        blank=True,
        through="CandidatesListParty",
    )
    contract_file = models.FileField(
        "koaliční smlouva",
        storage=protected_media_storage,
        upload_to=coalition_contract_file_path,
        null=True,
        blank=True,
        help_text="scan řádně schválené a podepsané smlouvy o volební spolupráci",
    )
    contract_ratification_url = models.URLField(
        "odkaz na schválení koaliční smlouvy", null=True, blank=True
    )
    program_url = models.URLField("odkaz na volební program", null=True, blank=True)

    is_handed_in = models.BooleanField(
        "podána", default=False, help_text="úspěšně podána na úřad"
    )
    municipality_verification_file = models.FileField(
        "doklad z úřadu o podání",
        storage=protected_media_storage,
        upload_to=municipality_verification_file_path,
        null=True,
        blank=True,
    )

    # info for printing
    title = models.CharField(
        "název volební strany", max_length=255, blank=True, null=True
    )
    official_location = models.CharField(
        "název volební obce",
        max_length=255,
        blank=True,
        null=True,
        help_text="úřední název volební obce (na kandidátní listinu a prohlášení kandidáta)",
    )
    agent = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        verbose_name="zmocněnec",
        null=True,
        blank=True,
        related_name="agents",
    )
    agent_first_name = models.CharField(
        "jméno zmocněnce", max_length=255, null=True, blank=True
    )
    agent_last_name = models.CharField(
        "příjmení zmocněnce", max_length=255, null=True, blank=True
    )
    agent_address = models.CharField(
        "adresa trvalého pobytu zmocněnce", max_length=255, null=True, blank=True
    )
    agent_email = models.EmailField(
        "email zmocněnce",
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    agent_phone = models.CharField(
        "telefon zmocněnce",
        max_length=255,
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    agent_databox_id = models.CharField(
        "ID datové schránky zmocněnce",
        max_length=255,
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    agent_substitute = models.ForeignKey(
        Person,
        on_delete=models.PROTECT,
        verbose_name="náhradník zmocněnce",
        null=True,
        blank=True,
        related_name="agent_substitutes",
    )
    agent_substitute_first_name = models.CharField(
        "jméno náhradníka zmocněnce", max_length=255, null=True, blank=True
    )
    agent_substitute_last_name = models.CharField(
        "příjmení náhradníka zmocněnce", max_length=255, null=True, blank=True
    )
    agent_substitute_address = models.CharField(
        "adresa trvalého pobytu náhradníka zmocněnce",
        max_length=255,
        null=True,
        blank=True,
    )
    agent_substitute_email = models.EmailField(
        "email náhradníka zmocněnce",
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    agent_substitute_phone = models.CharField(
        "telefon náhradníka zmocněnce",
        max_length=255,
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    agent_substitute_databox_id = models.CharField(
        "ID datové schránky náhradníka zmocněnce",
        max_length=255,
        null=True,
        blank=True,
        help_text="nepovinné, slouží pro efektivnější komunikaci",
    )
    municipality_address_name = models.CharField(
        "název úřadu", max_length=255, null=True, blank=True
    )
    municipality_address_street = models.CharField(
        "ulice a číslo popisné/orientační",
        max_length=255,
        null=True,
        blank=True,
    )
    municipality_address_city = models.CharField(
        "obec", max_length=255, null=True, blank=True
    )
    municipality_address_zip = models.CharField(
        "PSČ", max_length=6, null=True, blank=True
    )

    comments = GenericRelation(Comment)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "kandidátní listina"
        verbose_name_plural = "kandidátní listiny"
        unique_together = (("location", "election"),)
        ordering = ("-election__year", "election__type", "location")

    def __str__(self):
        return f"{self.location} ({self.election})"

    def save(self, *args, **kwargs):
        if self.substitutes_num > 0 and self.election.type == Election.Type.MUNICIPAL:
            if self.elected_num > 7:
                raise ValueError(
                    "V komunálních volbách je možné mít kandidáty navíc pouze na kandidátkách do 7 volených míst."
                )

            if self.substitutes_num > math.floor(self.elected_num / 3):
                raise ValueError("Příliš mnoho kandidátů navíc.")

        if self.extended_head_num:
            expected_head = math.ceil(self.elected_num / 7)
            if self.extended_head_num <= expected_head:
                raise ValueError(
                    "Zvýšený počet čelních kandidátů musí být větší než 1/7."
                )

        if self.agent:
            self.update_agent_from_person()

        if self.agent_substitute:
            self.update_agent_substitute_from_person()

        if self.election.type in [Election.Type.EUROPEAN, Election.Type.PRESIDENT]:
            self.location = self.election.get_type_display()

        if self.is_handed_in:
            self.is_frozen = True

        # There is also setup of field title hooked by signal because of M2M
        # relation. See parties_changed function.

        super().save(*args, **kwargs)

    def update_agent_from_person(self):
        if not self.is_frozen:
            self.agent_first_name = self.agent.official_first_name
            self.agent_last_name = self.agent.official_last_name
            self.agent_address = self.agent.permanent_address_in_line
            self.agent_email = self.agent.first_available_email
            self.agent_phone = self.agent.phone
            self.agent_databox_id = self.agent.databox_id

    def update_agent_substitute_from_person(self):
        if not self.is_frozen:
            self.agent_substitute_first_name = self.agent_substitute.official_first_name
            self.agent_substitute_last_name = self.agent_substitute.official_last_name
            self.agent_substitute_address = (
                self.agent_substitute.permanent_address_in_line
            )
            self.agent_substitute_email = self.agent_substitute.first_available_email
            self.agent_substitute_phone = self.agent_substitute.phone
            self.agent_substitute_databox_id = self.agent_substitute.databox_id

    @cached_property
    def candidates_count(self):
        return self.candidate_set.count()

    @property
    def total_num(self):
        return self.elected_num + self.substitutes_num

    @property
    def head_num(self):
        return self.extended_head_num or (math.ceil(self.total_num / 7) + 1)

    @admin.display(description="název")
    def change_link(self):
        url = reverse("admin:elections_candidateslist_change", args=(self.id,))
        return format_html('<a href="{}">{}</a>', url, self.location)

    @admin.display(description="typ")
    def type_short(self):
        return CandidatesList.TYPE_DISPLAY_SHORT[self.type]

    @admin.display(description="odkaz na volební program")
    def program_url_link(self):
        if self.program_url:
            return format_html(
                '<a href="{}">{}</a>', self.program_url, self.program_url
            )
        return "-"

    @admin.display(description="odkaz na schválení koaliční smlouvy")
    def contract_ratification_url_link(self):
        if self.contract_ratification_url:
            return format_html(
                '<a href="{}">{}</a>',
                self.contract_ratification_url,
                self.contract_ratification_url,
            )
        return "-"

    def get_pdf_filename(self):
        name = (
            unidecode(self.official_location or self.location or "")
            .replace(" ", "-")
            .replace(".", "")
            .replace(",", "")
        )
        if name:
            return f"kandidatni_listina_{self.id}_{name}.pdf"
        return f"kandidatni_listina_{self.id}.pdf"

    @property
    def is_municipal_coalition_with_independent(self):
        if self.type == CandidatesList.Type.COALITION:
            if self.parties.filter(shortcut=INDEPENDENT_PARTY_SHORTCUT).exists():
                return True
        return False

    def parties_print(self):
        parties = self.parties.exclude(shortcut=INDEPENDENT_PARTY_SHORTCUT).order_by(
            "order"
        )
        return ", ".join(map(attrgetter("name"), parties))

    def agent_print(self):
        info = [
            f"{self.agent_first_name} {self.agent_last_name}",
            self.agent_address,
            self.agent_phone,
            self.agent_email,
        ]
        if self.agent_databox_id:
            info.append(f"datová schránka: {self.agent_databox_id}")
        return ", ".join(p for p in info if p)

    def agent_substitute_print(self):
        info = [
            f"{self.agent_substitute_first_name} {self.agent_substitute_last_name}",
            self.agent_substitute_address,
            self.agent_substitute_phone,
            self.agent_substitute_email,
        ]
        if self.agent_substitute_databox_id:
            info.append(f"datová schránka: {self.agent_substitute_databox_id}")
        return ", ".join(p for p in info if p)

    def get_candidates_for_print(self):
        return self.candidate_set.filter(number__lte=self.total_num).order_by("number")

    def get_signatures_for_print(self):
        signatures_data = self.candidateslistparty_set.exclude(
            election_party__shortcut=INDEPENDENT_PARTY_SHORTCUT
        ).values_list(
            "eligible_person_name", "eligible_person_job", "election_party__name"
        )
        items = [f"{self.agent_first_name} {self.agent_last_name}<br>zmocněnec"]
        items += ["<br>".join(i) for i in signatures_data]
        if len(items) % 2 == 1:
            items += [""]
        return [items[i : i + 2] for i in range(0, len(items), 2)]

    def missing_info_for_print(self):
        missing = []

        if not self.title:
            missing.append("název volební strany")

        if not self.agent_first_name:
            missing.append("jméno zmocněnce")

        if not self.agent_last_name:
            missing.append("příjmení zmocněnce")

        if not self.agent_address:
            missing.append("trvalý pobyt zmocněnce")

        if not self.agent_substitute_first_name:
            missing.append("jméno náhradníka zmocněnce")

        if not self.agent_substitute_last_name:
            missing.append("příjmení náhradníka zmocněnce")

        if not self.agent_substitute_address:
            missing.append("trvalý pobyt náhradníka zmocněnce")

        if self.election.type == Election.Type.MUNICIPAL:
            if not self.official_location:
                missing.append("název volební obce")

        if not all(
            (
                self.municipality_address_name,
                self.municipality_address_street,
                self.municipality_address_city,
                self.municipality_address_zip,
            )
        ):
            missing.append("název a adresa úřadu")

        for party in self.candidateslistparty_set.exclude(
            election_party__shortcut=INDEPENDENT_PARTY_SHORTCUT
        ):
            if not party.eligible_person_name:
                missing.append(f"{party.election_party.name} - jméno oprávněné osoby")
            if not party.eligible_person_job:
                missing.append(f"{party.election_party.name} - funkce oprávněné osoby")

        return missing


class CandidatesListParty(models.Model):
    candidates_list = models.ForeignKey(
        CandidatesList, verbose_name="kandidátní listina", on_delete=models.CASCADE
    )
    election_party = models.ForeignKey(
        ElectionParty, verbose_name="volební strana", on_delete=models.PROTECT
    )
    order = models.IntegerField("pořadí tisku", default=0)
    eligible_person_name = models.CharField(
        "jméno oprávněné osoby", max_length=255, blank=True
    )
    eligible_person_job = models.CharField(
        "funkce oprávněné osoby", max_length=255, blank=True
    )

    class Meta:
        verbose_name = "informace volební strana"
        verbose_name_plural = "informace volebních stran"
        ordering = ["order"]

    def save(self, *args, **kwargs):
        if (
            not self.eligible_person_name
            and not self.eligible_person_job
            and self.election_party.shortcut == PIRATES_PARTY_SHORTCUT
        ):
            if self.candidates_list.election.type == Election.Type.MUNICIPAL:
                if self.candidates_list.team.type == Team.Type.KS:
                    region = self.candidates_list.team
                else:
                    region = self.candidates_list.team.region
                tm = TeamMembership.objects.active().get(
                    team__region=region,
                    team__type=Team.Type.PKS,
                    role=TeamMembership.Role.HEAD,
                )
                self.eligible_person_name = tm.person.official_name
                self.eligible_person_job = (
                    f"předseda krajského sdružení - {region.name}"
                )
            else:
                tm = TeamMembership.objects.active().get(
                    team__type=Team.Type.RP, role=TeamMembership.Role.HEAD
                )
                self.eligible_person_name = tm.person.official_name
                self.eligible_person_job = "předseda strany"
        super().save(*args, **kwargs)


class Candidate(models.Model):
    """
    Model reprezentující kandidáta.
    """

    class Sex(models.TextChoices):
        MALE = "M", "muž"
        FEMALE = "F", "žena"

    candidates_list = models.ForeignKey(
        CandidatesList, on_delete=models.PROTECT, verbose_name="kandidátní listina"
    )
    number = models.IntegerField("poř. číslo")
    nominated_by = models.ForeignKey(
        ElectionParty,
        on_delete=models.PROTECT,
        verbose_name="navrhující strana",
        related_name="nominated_candidates",
    )
    affiliation = models.ForeignKey(
        ElectionParty,
        on_delete=models.PROTECT,
        verbose_name="politická příslušnost",
        related_name="affiliated_candidates",
    )

    person = models.ForeignKey(
        Person, on_delete=models.PROTECT, verbose_name="osoba", null=True, blank=True
    )
    first_name = models.CharField("úřední jména", max_length=255, blank=True)
    last_name = models.CharField("úřední příjmení", max_length=255, blank=True)
    degree_before_name = models.CharField(
        "tituly před jménem", max_length=255, null=True, blank=True
    )
    degree_after_name = models.CharField(
        "tituly za jménem", max_length=255, null=True, blank=True
    )
    birth_date = models.DateField("datum narození", null=True, blank=True)
    official_sex = models.CharField(
        "úřední pohlaví", max_length=1, choices=Sex.choices, null=True, blank=True
    )
    occupation = models.CharField("povolání", max_length=255, null=True, blank=True)
    residence = models.CharField(
        "bydliště",
        max_length=255,
        null=True,
        blank=True,
        help_text="obec případně část obce trvalého, případně u občanů EU přechodného, pobytu",
    )
    email = models.EmailField("kontaktní email", null=True, blank=True)
    phone = models.CharField("telefon", max_length=255, null=True, blank=True)
    permanent_address = models.CharField(
        "trvalá adresa",
        max_length=255,
        null=True,
        blank=True,
        help_text="trvalá adresa pro tisk prohlášení kandidáta",
    )

    decision_url = models.URLField(
        "odkaz na primárky/doplnění",
        null=True,
        blank=True,
        help_text="na vyhlášení výsledku primárních voleb, případně usnesení o doplnění kandidáta",
    )
    profile_url = models.URLField("odkaz na veřejný profil", null=True, blank=True)
    is_decision_ok = models.BooleanField("primárky/doplnění", default=False)
    has_cv = models.BooleanField("veřejný profil", default=False)
    has_photo = models.BooleanField("fotografie", default=False)
    meets_the_conditions = models.BooleanField(
        "splňuje podmínky kandidatury", default=False
    )
    has_signed_declaration = models.BooleanField("prohlášení podepsáno", default=False)
    declaration_file = models.FileField(
        "scan prohlášení",
        storage=protected_media_storage,
        upload_to=declaration_file_path,
        null=True,
        blank=True,
    )
    is_declaration_file_ok = models.BooleanField(
        "scan prohlášení je v pořádku", default=False
    )
    we_have_declaration = models.BooleanField("máme originál prohlášení", default=False)
    is_declaration_handed_in = models.BooleanField(
        "prohlášení odevzdáno na úřad", default=False
    )
    extra_file = models.FileField(
        "doplňující příloha",
        storage=protected_media_storage,
        upload_to=extra_file_path,
        null=True,
        blank=True,
        help_text="doplňující prohlášení, kodex, závazek, či jiná příloha",
    )
    comments = GenericRelation(Comment)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "kandidát"
        verbose_name_plural = "kandidáti"
        unique_together = (("candidates_list", "number"),)
        ordering = ("candidates_list", "number")

    def __str__(self):
        return f"{self.number}. {self.first_name} {self.last_name}"

    def save(self, *args, **kwargs):
        if self.person:
            self.update_from_person()

        super().save(*args, **kwargs)

        if self.candidates_list.election.type in [
            Election.Type.PARLIMENT,
            Election.Type.EUROPEAN,
            Election.Type.REGIONAL,
            Election.Type.SENATE,
        ]:
            add_candidate_to_candidates_groups(self)

    def delete(self, *args, **kwargs):
        if self.candidates_list.election.type in [
            Election.Type.PARLIMENT,
            Election.Type.EUROPEAN,
            Election.Type.REGIONAL,
            Election.Type.SENATE,
        ]:
            remove_candidate_from_candidates_groups(self)

        return super().delete(*args, **kwargs)

    @property
    def is_frozen(self):
        return self.candidates_list.is_frozen

    @property
    def is_nominated_by_pirates(self):
        return self.nominated_by.shortcut == PIRATES_PARTY_SHORTCUT

    def update_from_person(self):
        if not self.is_frozen:
            self.first_name = self.person.official_first_name
            self.last_name = self.person.official_last_name
            self.degree_before_name = self.person.degree_before_name
            self.degree_after_name = self.person.degree_after_name
            self.birth_date = self.person.birth_date
            self.official_sex = self.person.official_sex
            self.permanent_address = self.person.permanent_address_in_line

    def get_declaration_pdf_filename(self):
        name = (
            unidecode(self.full_name())
            .replace(" ", "-")
            .replace(".", "")
            .replace(",", "")
        )
        return f"prohlaseni_{self.number}_{name}.pdf"

    def can_print_declaration(self, user):
        from users.config import has_change_permission  # circular import

        if user.person == self.person:
            return True

        return has_change_permission(user, self, self.candidates_list.team)

    def missing_info_for_declaration(self):
        missing = []
        if (
            self.candidates_list.election.type == Election.Type.MUNICIPAL
            and not self.candidates_list.official_location
        ):
            missing.append("název volební obce (na kandidátní listině)")
        if not self.candidates_list.title:
            missing.append("název volební strany (na kandidátní listině)")
        if not self.first_name:
            missing.append("úřední jména")
        if not self.last_name:
            missing.append("úřední příjmení")
        if not self.occupation:
            missing.append("povolání")
        if not self.birth_date:
            missing.append("datum narození")
        if not self.get_email():
            missing.append("kontaktní email")
        if not self.get_phone():
            missing.append("telefon")
        return missing

    @property
    def must_be_member_or_supporter(self):
        if not self.is_nominated_by_pirates:
            return False

        if (
            self.candidates_list.election.type == Election.Type.MUNICIPAL
            and self.number > self.candidates_list.head_num
        ):
            return False

        return True

    @property
    def is_photo_and_profile_mandatory(self):
        return self.must_be_member_or_supporter

    def get_email(self):
        if self.person:
            return self.person.first_available_email
        return self.email

    def get_phone(self):
        if self.person:
            return self.person.phone
        return self.phone

    @admin.display(description="kontaktní email")
    def person_email(self):
        return self.person.first_available_email

    @admin.display(description="telefon")
    def person_phone(self):
        return self.person.phone or "-"

    @admin.display(description="jméno")
    def full_name(self):
        parts = [self.degree_before_name, self.first_name, self.last_name]
        return make_name(parts, self.degree_after_name) or f"bezejmenný {self.id}"

    @admin.display(description="věk", empty_value=format_red("?"))
    def age(self):
        if self.candidates_list.election.first_round_end and self.birth_date:
            delta = relativedelta(
                self.candidates_list.election.first_round_end.date(), self.birth_date
            )
            return delta.years
        return None

    @admin.display(description="status")
    def status(self):
        if self.person:
            return self.person.colored_status()
        return "-"

    @admin.display(description="pozice")
    def position(self):
        if self.number == 1:
            return "lídr"
        if self.number <= self.candidates_list.head_num:
            return "čelo"
        if self.number > self.candidates_list.total_num:
            return "náhradník"
        if (
            self.candidates_list.substitutes_num
            and self.candidates_list.elected_num
            < self.number
            <= self.candidates_list.total_num
        ):
            return "navíc"
        if self.number <= math.ceil(self.candidates_list.total_num / 7 * 3):
            return "3/7"
        return "ostatní"

    @admin.display(description="odkaz na primárky/doplnění")
    def decision_url_link(self):
        if self.decision_url:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                self.decision_url,
                self.decision_url,
            )
        return format_red("?")

    @admin.display(description="odkaz na veřejný profil")
    def profile_url_link(self):
        if self.profile_url:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                self.profile_url,
                self.profile_url,
            )
        return format_red("?")

    @admin.display(description="povolání")
    def occupation_alt(self):
        return self.occupation or format_red("?")

    @admin.display(description="bydliště")
    def residence_alt(self):
        return self.residence or format_red("?")

    @admin.display(description="datum narození")
    def birth_date_alt(self):
        return self.birth_date or format_red("?")

    @admin.display(description="úřední pohlaví")
    def official_sex_alt(self):
        return self.get_official_sex_display() or format_red("?")

    @admin.display(description=mark_safe('<abbr title="úřední pohlaví">UP</abbr>'))
    def has_official_sex(self):
        if self.official_sex:
            return bool_icon_dimmed(True)
        return format_red("?")

    @admin.display(description="veřejný profil")
    def has_cv_icon(self):
        if self.is_photo_and_profile_mandatory:
            return bool_icon(self.has_cv, "veřejný profil")
        return bool_icon_optional(self.has_cv, "veřejný profil")

    @admin.display(description="fotografie")
    def has_photo_icon(self):
        if self.is_photo_and_profile_mandatory:
            return bool_icon(self.has_photo, "fotografie")
        return bool_icon_optional(self.has_photo, "fotografie")

    @property
    def is_member_or_supporter(self):
        if self.person:
            if self.person.is_member or self.person.is_supporter:
                return True
        return False

    @admin.display(description="člen/RegP")
    def is_member_or_supporter_icon(self):
        if self.must_be_member_or_supporter:
            return bool_icon(self.is_member_or_supporter, "člen/RegP")
        return bool_icon_optional(self.is_member_or_supporter, "člen/RegP")

    def missing_info_for_print(self):
        missing = []
        if not self.first_name:
            missing.append("úřední jméno")
        if not self.last_name:
            missing.append("úřední příjmení")
        if not self.birth_date:
            missing.append("datum narození")
        if not self.official_sex:
            missing.append("úřední pohlaví")
        if not self.occupation:
            missing.append("povolání")
        if not self.residence:
            missing.append("bydliště")
        return missing


def parties_changed(sender, instance, **kwargs):
    if instance.type == CandidatesList.Type.SOLO:
        party = instance.parties.first()
        if party and instance.title != party.name:
            instance.title = party.name
            instance.save()


m2m_changed.connect(parties_changed, sender=CandidatesList.parties.through)
