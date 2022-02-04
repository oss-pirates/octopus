from django.db import models
from simple_history.models import HistoricalRecords

from organization.models import Team
from people.models import Person


class Election(models.Model):
    """
    Model reprezentující volby.
    """

    SENATE = "senate"
    PARLIMENT = "parliment"
    EUROPEAN = "european"
    REGIONAL = "regional"
    MUNICIPAL = "municipal"

    TYPE_CHOICES = (
        (SENATE, "Senát"),
        (PARLIMENT, "Poslanecká sněmovna"),
        (EUROPEAN, "Evropský parlament"),
        (REGIONAL, "Zastupitelstva krajů"),
        (MUNICIPAL, "Zastupitelstva obcí"),
    )

    type = models.CharField(
        "druh voleb", max_length=10, choices=TYPE_CHOICES, db_index=True
    )
    year = models.IntegerField("rok")

    history = HistoricalRecords()

    class Meta:
        verbose_name = "volby"
        verbose_name_plural = "volby"
        unique_together = (("type", "year"),)
        ordering = ("-year", "type")

    def __str__(self):
        return f"{self.get_type_display()} {self.year}"


class CandidatesList(models.Model):
    """
    Model reprezentující kandidátní listinu.
    """

    SOLO = "solo"
    COALITION = "coalition"
    PARTIES_AND_INDEPENDENT = "parties_and_independent"

    TYPE_CHOICES = (
        (SOLO, "samostatná kandidátní listina"),
        (COALITION, "koaliční kandidátní listina"),
        (PARTIES_AND_INDEPENDENT, "sdružení stran a nezávislých kandidátů"),
    )

    election = models.ForeignKey(
        Election, on_delete=models.PROTECT, verbose_name="volby"
    )
    type = models.CharField(
        "typ listiny", max_length=25, choices=TYPE_CHOICES, db_index=True
    )
    title = models.CharField(
        "název", max_length=255, help_text="název kraje, obce, senátního obvodu, apod."
    )
    elected_num = models.IntegerField("volených míst")
    substitutes_num = models.IntegerField("náhradníků")
    team = models.ForeignKey(
        Team, verbose_name="oblastní sdružení", on_delete=models.PROTECT
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "kandidátní listina"
        verbose_name_plural = "kandidátní listiny"
        unique_together = (("title", "election"),)

    def __str__(self):
        return f"{self.title} ({self.election})"


class Candidate(models.Model):
    """
    Model reprezentující kandidáta.
    """

    MALE = "M"
    FEMALE = "F"

    SEX_CHOICES = (
        (MALE, "muž"),
        (FEMALE, "žena"),
    )

    candidates_list = models.ForeignKey(
        CandidatesList, on_delete=models.PROTECT, verbose_name="kandidátní listina"
    )
    number = models.IntegerField("pořadové číslo")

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
        "úřední pohlaví", max_length=1, choices=SEX_CHOICES, null=True, blank=True
    )
    occupation = models.CharField("povolání", max_length=255, null=True, blank=True)
    residence = models.CharField("bydliště", max_length=255, null=True, blank=True)
    email = models.EmailField("kontaktní email", null=True, blank=True)
    phone = models.CharField("telefon", max_length=255, null=True, blank=True)

    has_cv = models.BooleanField("životopis", default=False)
    has_photo = models.BooleanField("fotografie", default=False)
    has_signed_declaration = models.BooleanField("podepsal prohlášení", default=False)
    note = models.TextField(
        "poznámka",
        null=True,
        blank=True,
        help_text="Poznámka je společná a vidí ji všichni kdo mají přístup do administrace.",
    )

    history = HistoricalRecords()

    class Meta:
        verbose_name = "kandidát"
        verbose_name_plural = "kandidáti"
        unique_together = (("candidates_list", "number"),)

    def __str__(self):
        return f"{self.number}. {self.first_name} {self.last_name}"
