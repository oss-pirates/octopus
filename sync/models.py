from functools import partial

from django.contrib import admin
from django.db import models, transaction

from organization.models import Team
from sync.connections import mailtrain_db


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
        # after delete we have to pass namespace_id because it may not be in managed
        # namaspaces anymore and we still want to remove it from persons namespaces
        self._refresh_mailtrain_shares(extra_managed_namespaces=[self.namespace_id])

    def _refresh_mailtrain_shares(self, extra_managed_namespaces=None):
        from .tasks import refresh_mailtrain_shares  # circular import

        for person_id in self.team.memberships.active().values_list(
            "person_id", flat=True
        ):
            transaction.on_commit(
                partial(
                    refresh_mailtrain_shares.delay,
                    person_id,
                    extra_managed_namespaces=extra_managed_namespaces,
                )
            )

    @admin.display(description="Mailtrain namespace")
    def namespace_name(self):
        namespace = mailtrain_db.select_namespace(self.namespace_id)
        return namespace.name
