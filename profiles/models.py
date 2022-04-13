from urllib.parse import urljoin

from django.conf import settings
from django.contrib import admin
from django.db import models
from django.utils.safestring import mark_safe
from markdownx.models import MarkdownxField
from markdownx.utils import markdownify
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

    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.CASCADE)
    kind = models.CharField(
        "druh profilu",
        max_length=16,
        choices=KIND_CHOICES,
        default=PERSONAL,
        db_index=True,
    )
    is_deleted = models.BooleanField("smazaný", default=False, db_index=True)

    lide_db_id = models.IntegerField(
        "ID v databázi Lidé", unique=True, null=True, blank=True
    )

    email = models.EmailField("email", max_length=100, blank=True, null=True)
    phone = models.CharField("telefon", max_length=100, blank=True, null=True)
    web_url = models.URLField("osobní web", blank=True, null=True)
    facebook_url = models.URLField("Facebook URL", blank=True, null=True)
    twitter_url = models.URLField("Twitter URL", blank=True, null=True)
    instagram_url = models.URLField("Instagram URL", blank=True, null=True)
    youtube_url = models.URLField("YouTube URL", blank=True, null=True)
    flickr_url = models.URLField("Flickr URL", blank=True, null=True)
    tiktok_url = models.URLField("TikTok URL", blank=True, null=True)
    mastodon_url = models.URLField("Mastodon URL", blank=True, null=True)
    text_short = models.TextField("krátké shrnutí", null=True, default=None)
    text_long = MarkdownxField("text medailonku", null=True, default=None)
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
        verbose_name = "medailonek"
        verbose_name_plural = "medailonky"
        constraints = [
            models.UniqueConstraint(
                fields=["person", "kind"],
                condition=models.Q(is_deleted=False),
                name="unique_live_profiles",
            )
        ]

    def __str__(self):
        return f"{self.get_kind_display()} medailonek pro {self.person}"

    @admin.display(description="text medailonku")
    def text_long_html(self):
        return mark_safe(markdownify(self.text_long))

    @property
    def is_old(self):
        return self.kind in [
            Profile.REPRESENTATIVE,
            Profile.PARLIMENTARY,
            Profile.PERSONAL,
        ]

    @property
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
