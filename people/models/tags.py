from django.conf import settings
from django.contrib import admin
from django.contrib.contenttypes.models import ContentType
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.lookups import Unaccent
from django.db import models
from django.utils.html import format_html
from django_jsonform.models.fields import JSONField
from taggit.models import ItemBase, TagBase

from octopus.utils import Color
from shared.utils import running_in_octopus_admin


class SystemTag(TagBase):
    class Meta:
        verbose_name = "Systémový tag"
        verbose_name_plural = "Systémové tagy"
        ordering = (Unaccent("name"),)


class PersonSystemTags(ItemBase):
    tag = models.ForeignKey(
        SystemTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class ProblemTag(TagBase):
    class Meta:
        verbose_name = "Problémový tag"
        verbose_name_plural = "Problémové tagy"
        ordering = (Unaccent("name"),)


class PersonProblemTags(ItemBase):
    tag = models.ForeignKey(
        ProblemTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class InterestTag(TagBase):
    class Meta:
        verbose_name = "Zájmový tag"
        verbose_name_plural = "Zájmové tagy"
        ordering = (Unaccent("name"),)


class PersonInterestTags(ItemBase):
    tag = models.ForeignKey(
        InterestTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class SkillTag(TagBase):
    class Meta:
        verbose_name = "Dovednostní tag"
        verbose_name_plural = "Dovednostní tagy"
        ordering = (Unaccent("name"),)


class PersonSkillTags(ItemBase):
    tag = models.ForeignKey(
        SkillTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class NalodeniTag(TagBase):
    class Meta:
        verbose_name = "Tag z nalodění"
        verbose_name_plural = "Tagy z nalodění"
        ordering = (Unaccent("name"),)


class PersonNalodeniTags(ItemBase):
    tag = models.ForeignKey(
        NalodeniTag, on_delete=models.CASCADE, related_name="%(app_label)s_%(class)ss"
    )
    content_object = models.ForeignKey("Person", on_delete=models.CASCADE)


class PersonTagsLog(models.Model):
    """
    Model pro logování změn v tagování osob.

    Loguje se pomocí signálu m2m_changed a handleru `log_tags_changes`.
    """

    class Event(models.TextChoices):
        ADD = "add", "přidání"
        REMOVE = "remove", "odebrání"

    TAGS_SCHEMA = {
        "type": "list",
        "default": [],
        "items": {
            "type": "dict",
            "title": "tag",
            "keys": {
                "id": {"type": "integer", "title": "id"},
                "name": {"type": "string", "title": "název"},
            },
        },
    }

    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    event = models.CharField(
        "událost", max_length=10, choices=Event.choices, db_index=True
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="uživatel",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    as_role = models.CharField("v roli", max_length=255, null=True, blank=True)
    person = models.ForeignKey(
        "people.Person", verbose_name="osoba", on_delete=models.CASCADE
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    tag_ids = ArrayField(models.IntegerField())
    # denormalized tag names for future reference if tag object gets deleted
    tag_names = JSONField("tagy", schema=TAGS_SCHEMA)

    class Meta:
        verbose_name = "log změny tagů osoby"
        verbose_name_plural = "logy změn tagů osob"
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        if running_in_octopus_admin():
            self.as_role = self.user.get_active_group().name if self.user else None
        if self._state.adding:
            tag_cls = self.content_type.model_class()
            tags = tag_cls.objects.filter(id__in=self.tag_ids)
            self.tag_names = [{"id": t.id, "name": t.name} for t in tags]
        super().save(*args, **kwargs)

    def get_tags(self):
        tag_cls = self.content_type.model_class()
        objs = {t.id: t for t in tag_cls.objects.filter(id__in=self.tag_ids)}
        return [
            {"id": t["id"], "name": t["name"], "obj": objs.get(t["id"], None)}
            for t in self.tag_names
        ]

    @admin.display(description="uživatel")
    def user_info(self):
        if self.as_role:
            return format_html(
                '{} <span style="color: #{};">({})</span>',
                self.user,
                Color.GREY,
                self.as_role,
            )
        return self.user or ""


def log_tags_changes(sender, instance, action, **kwargs):
    if not kwargs["pk_set"]:
        return

    if action == "post_add":
        event = PersonTagsLog.Event.ADD
    elif action == "post_remove":
        event = PersonTagsLog.Event.REMOVE
    else:
        return

    # _history_user attribute comes from django-simple-history
    user = getattr(instance, "_history_user", None)
    content_type = ContentType.objects.get_for_model(kwargs["model"])
    PersonTagsLog.objects.create(
        event=event,
        person=instance,
        user=user,
        content_type=content_type,
        tag_ids=list(kwargs["pk_set"]),
    )
