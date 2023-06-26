from django.conf import settings
from django.contrib import admin
from django.db import models
from django.utils.html import format_html

from octopus.utils import Color


class PersonActionLog(models.Model):
    class Action(models.TextChoices):
        CHANGE_USERNAME = "change_username", "změna username"
        ANONYMIZE = "anonymize", "anonymizace"
        DELETE = "delete", "smazání"
        DEACTIVATE = "deactivate", "deaktivace"

    action = models.CharField(
        "akce",
        max_length=20,
        choices=Action.choices,
        db_index=True,
        null=False,
        blank=False,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, verbose_name="uživatel", on_delete=models.PROTECT
    )
    as_role = models.CharField("v roli", max_length=255)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    person = models.ForeignKey(
        "people.Person", on_delete=models.SET_NULL, null=True, blank=True
    )
    octopus_id = models.IntegerField("ID ve Chobotnici", null=True, blank=True)
    keycloak_id = models.CharField("Keycloak ID", max_length=40, null=True, blank=True)
    forum_id = models.IntegerField("Fórum ID", null=True, blank=True)
    zulip_id = models.IntegerField("Zulip ID", null=True, blank=True)
    mailtrain_id = models.IntegerField("Mailtrain ID", null=True, blank=True)
    codimd_id = models.CharField("CodiMD ID", max_length=40, null=True, blank=True)
    username = models.CharField(
        "uživatelské jméno", max_length=255, null=True, blank=True
    )
    previous_username = models.CharField(
        "předchozí uživatelské jméno", max_length=255, null=True, blank=True
    )
    note = models.CharField("poznámka", max_length=255, null=True, blank=True)

    class Meta:
        verbose_name = "log akce osoby"
        verbose_name_plural = "log akcí osob"
        ordering = ("-created_at",)

    def save(self, *args, **kwargs):
        group = self.user.get_active_group()
        if group:
            self.as_role = group.name
        super().save(*args, **kwargs)

    @admin.display(description="uživatel")
    def user_info(self):
        return format_html(
            '{} <span style="color: #{};">({})</span>',
            self.user,
            Color.GREY,
            self.as_role or "",
        )

    def copy_person_info(self, person):
        self.octopus_id = person.id
        self.keycloak_id = person.keycloak_id
        self.forum_id = person.forum_id
        self.zulip_id = person.zulip_id
        self.mailtrain_id = person.mailtrain_id
        self.codimd_id = person.codimd_id
