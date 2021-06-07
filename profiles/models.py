from django.db import models
from markdownx.models import MarkdownxField

from people.models import Person

from .utils import profile_photo_path


class Profile(models.Model):
    """
    Model reprezentující veřejný profil osoby.
    """

    PERSONAL = "personal"
    PIRATE = "pirate"
    REPRESENTATIVE = "representative"
    PARLIMENTARY = "parlimentary"

    KIND_CHOICES = (
        (PERSONAL, "osobní"),
        (PIRATE, "pirátský"),
        (REPRESENTATIVE, "zastupitelský"),
        (PARLIMENTARY, "poslanecký"),
    )

    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    kind = models.CharField("druh profilu", max_length=16, choices=KIND_CHOICES)

    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )

    # temporary data before we decide what to do with them
    deg_before = models.CharField(
        "titul před jménem", max_length=100, default=None, blank=True, null=True
    )
    deg_after = models.CharField(
        "titul za jménem", max_length=100, default=None, blank=True, null=True
    )
    email = models.EmailField(
        "email", max_length=100, default=None, blank=True, null=True
    )
    phone = models.CharField(
        "telefon", max_length=100, default=None, blank=True, null=True
    )
    facebook_url = models.URLField(
        "facebook profil", default=None, blank=True, null=True
    )
    twitter_url = models.URLField("Twitter profil", default=None, blank=True, null=True)
    instagram_url = models.URLField(
        "instagram profil", default=None, blank=True, null=True
    )
    office_address = models.CharField(
        "kancelář - adresa", max_length=100, default=None, blank=True, null=True
    )
    office_city = models.CharField(
        "kancelář - město", max_length=100, default=None, blank=True, null=True
    )
    office_country = models.CharField(
        "kancelář - stát", max_length=100, default=None, blank=True, null=True
    )
    office_zip = models.CharField(
        "kancelář - PSČ", max_length=20, default=None, blank=True, null=True
    )
    text_short = MarkdownxField(
        "krátké shrnutí medailonku", blank=True, null=True, default=None
    )
    text_long = MarkdownxField("medailonek", blank=True, null=True, default=None)
    text_why = MarkdownxField(
        "kam kandiduji a proč", blank=True, null=True, default=None
    )
    photo = models.ImageField(
        "fotografie",
        upload_to=profile_photo_path,
        blank=True,
        null=True,
        help_text="maximální velikost 2MB",
    )

    class Meta:
        unique_together = (("person", "kind"),)

    @property
    def office(self):
        parts = (
            self.office_address,
            " ".join(p for p in (self.office_zip, self.office_city) if p),
            self.office_country,
        )
        return "\n".join(p for p in parts if p)
