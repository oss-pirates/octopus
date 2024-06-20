from django.db import models


class PersonConsentLog(models.Model):
    class Consent(models.TextChoices):
        CONTACT_BY_KOKS = "contact_by_koks", "lze kontaktovat - zapojení"
        CONTACT_FOR_DONATIONS = "contact_for_donations", "lze kontaktovat - dary"
        SMS_VOTING = "sms_voting", "SMS upozornění na hlasování"
        SMS_FOR_CF = "sms_for_cf", "mimořádné SMS pro CF"
        SMS_INFO = "sms_info", "informační SMS"

    class Action(models.TextChoices):
        GIVE = "give", "dal/a souhlas"
        REVOKE = "revoke", "odvolal/a souhlas"

    consent = models.CharField(
        "souhlas",
        max_length=25,
        choices=Consent.choices,
        db_index=True,
        null=False,
        blank=False,
    )
    action = models.CharField(
        "akce",
        max_length=10,
        choices=Action.choices,
        db_index=True,
        null=False,
        blank=False,
    )
    person = models.ForeignKey("people.Person", on_delete=models.CASCADE)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)

    class Meta:
        verbose_name = "log souhlasu osoby"
        verbose_name_plural = "logy souhlasů osob"
        ordering = ("-created_at",)
