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

    class Kind(models.TextChoices):
        POLITICAL = "political", "politický"
        PIRATE = "pirate", "pirátský"
        PERSONAL = "personal", "osobní"
        REPRESENTATIVE = "representative", "zastupitelský"
        PARLIMENTARY = "parlimentary", "poslanecký"

    person = models.ForeignKey(Person, verbose_name="osoba", on_delete=models.CASCADE)
    kind = models.CharField(
        "druh profilu",
        max_length=16,
        choices=Kind.choices,
        default=Kind.PERSONAL,
        db_index=True,
    )
    is_deleted = models.BooleanField("smazaný", default=False, db_index=True)
    changed_at = models.DateTimeField("změněno", auto_now=True)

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
    calendar_url = models.URLField(
        "URL kalendáře",
        null=True,
        blank=True,
        help_text="Veřejný odkaz na přímé zobrazení kalendáře (stránku s kalendářem) ve webovém prohlížeči. (Ověř funkčnost v anonymním okně prohlížeče.)",
    )
    calendar_ical_url = models.URLField(
        "URL kalendáře iCal",
        null=True,
        blank=True,
        help_text="Veřejný odkaz pro sdílení kalendáře ve formátu iCal do kalendářových aplikací, pro integrace na weby, apod. (Ověř funkčnost v anonymním okně prohlížeče.)",
    )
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
        base_manager_name = "objects"
        ordering = ("-changed_at",)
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
            Profile.Kind.REPRESENTATIVE,
            Profile.Kind.PARLIMENTARY,
            Profile.Kind.PERSONAL,
        ]

    @property
    def directory_url(self):
        return urljoin(settings.DIRECTORY_URL, f"profil/{self.id}/")

    @property
    def photo_url(self):
        return urljoin(settings.DIRECTORY_URL, f"media/{self.photo}")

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
