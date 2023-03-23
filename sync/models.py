from django.db import models

from organization.models import Team


class MailtrainTeamShare(models.Model):
    """
    Model na sdílení Mailtrain namespace se spravujícím týmem.
    """

    namespace_id = models.IntegerField("Mailtrain Namespace ID")
    team = models.ForeignKey(Team, verbose_name="tým", on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Mailtrain sdílení"
        verbose_name_plural = "Mailtrain sdílení"
        ordering = ("namespace_id", "team")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        self._refresh_mailtrain_shares()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self._refresh_mailtrain_shares()

    def _refresh_mailtrain_shares(self):
        from .tasks import refresh_mailtrain_shares  # circular import

        for person_id in self.team.memberships.active().values_list(
            "person_id", flat=True
        ):
            refresh_mailtrain_shares.delay(person_id)
