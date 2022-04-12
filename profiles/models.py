from urllib.parse import urljoin

from django.conf import settings
from django.db import models
from markdownx.models import MarkdownxField
from simple_history.models import HistoricalRecords

from people.models import Person

from .managers import ProfileQuerySet
from .utils import profile_photo_path


class Profile(models.Model):
    """
    Model reprezentující veřejný medailonek osoby.
    """

    TEXT_SHORT_MAX_LENGTH = 400

    POLITICAL = "political"
    PIRATE = "pirate"
    PERSONAL = "personal"
    REPRESENTATIVE = "representative"
    PARLIMENTARY = "parlimentary"

    KIND_CHOICES = (
        (POLITICAL, "politický"),
        (PIRATE, "pirátský"),
        (PERSONAL, "osobní"),
        (REPRESENTATIVE, "zastupitelský"),
        (PARLIMENTARY, "poslanecký"),
    )

    person = models.ForeignKey(Person, on_delete=models.CASCADE)
    kind = models.CharField(
        "druh profilu", max_length=16, choices=KIND_CHOICES, default=PERSONAL
    )
    is_deleted = models.BooleanField("smazaný", default=False)

    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )

    email = models.EmailField("email", max_length=100, blank=True, null=True)
    phone = models.CharField("telefon", max_length=100, blank=True, null=True)
    facebook_url = models.URLField("Facebook URL", blank=True, null=True)
    twitter_url = models.URLField("Twitter URL", blank=True, null=True)
    instagram_url = models.URLField("Instagram URL", blank=True, null=True)
    text_short = models.TextField("krátké shrnutí", blank=True, null=True, default=None)
    text_long = MarkdownxField("text medailonku", blank=True, null=True, default=None)
    photo = models.ImageField(
        "fotografie",
        upload_to=profile_photo_path,
        blank=True,
        null=True,
        help_text="maximální velikost 2MB",
    )

    objects = ProfileQuerySet.as_manager()

    history = HistoricalRecords()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["person", "kind"],
                condition=models.Q(is_deleted=False),
                name="unique_live_profiles",
            )
        ]

    @property
    def is_old(self):
        return self.kind in [
            Profile.REPRESENTATIVE,
            Profile.PARLIMENTARY,
            Profile.PERSONAL,
        ]

    def directory_url(self):
        return urljoin(settings.DIRECTORY_URL, f"profil/{self.pk}/")

    def soft_delete(self):
        self.is_deleted = True
        self.email = None
        self.phone = None
        self.facebook_url = None
        self.twitter_url = None
        self.instagram_url = None
        self.text_short = None
        self.text_long = None
        self.photo.delete()
        self.save()
