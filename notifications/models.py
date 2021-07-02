from django.db import models
from django.template import engines
from simple_history.models import HistoricalRecords


class EmailTemplate(models.Model):
    """
    Template pro notifikační emaily.
    """

    PAYMENT_NOTIFICATION = "payment_notification"
    PAYMENT_REMINDER = "payment_reminder"
    LATE_PAYMENTS_TO_AO = "late_payments_to_ao"
    LATE_PAYMENTS_TO_KOKS = "late_payments_to_koks"
    LATE_PAYMENTS_TO_PRESIDIUM = "late_payments_to_presidium"

    TYPE_CHOICES = (
        (PAYMENT_NOTIFICATION, "notifikace blížící se splatnosti příspěvku pro člena"),
        (PAYMENT_REMINDER, "upomínka platby příspěvku pro člena"),
        (LATE_PAYMENTS_TO_AO, "upozornění na členy s příspěvkem po splatnosti pro AO"),
        (
            LATE_PAYMENTS_TO_KOKS,
            "upozornění na členy s příspěvkem po splatnosti pro KoKs",
        ),
        (
            LATE_PAYMENTS_TO_PRESIDIUM,
            "upozornění na členy s příspěvkem po splatnosti pro PKS/PMS",
        ),
    )

    HTML = "html"
    TEXT = "text"

    FORMAT_CHOICES = (
        (HTML, "HTML"),
        (TEXT, "prostý text"),
    )

    type = models.CharField("typ", max_length=30, choices=TYPE_CHOICES, unique=True)
    format = models.CharField(
        "formát", max_length=10, choices=FORMAT_CHOICES, default=TEXT
    )
    subject = models.CharField("předmět", max_length=255)
    body = models.TextField("obsah")

    history = HistoricalRecords()

    class Meta:
        verbose_name = "šablona emailu"
        verbose_name_plural = "šablony emailů"

    def __str__(self):
        return self.get_type_display()

    def render(self, context=None):
        django_engine = engines["django"]
        template = django_engine.from_string(self.body)
        return template.render(context)
