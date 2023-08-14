from django.db import models

from octopus.models import UserAsRoleMixin


class PersonActionLog(UserAsRoleMixin):
    class Action(models.TextChoices):
        CHANGE_USERNAME = "change_username", "změna username"
        ANONYMIZE = "anonymize", "anonymizace"
        DELETE = "delete", "smazání"
        DEACTIVATE = "deactivate", "deaktivace"
        REACTIVATE = "reactivate", "reaktivace"

    action = models.CharField(
        "akce",
        max_length=20,
        choices=Action.choices,
        db_index=True,
        null=False,
        blank=False,
    )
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

    def copy_person_info(self, person):
        self.octopus_id = person.id
        self.keycloak_id = person.keycloak_id
        self.forum_id = person.forum_id
        self.zulip_id = person.zulip_id
        self.mailtrain_id = person.mailtrain_id
        self.codimd_id = person.codimd_id
