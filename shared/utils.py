from django.conf import settings


def running_in_octopus_admin():
    return settings.PROJECT_NAME == "pj_octopus"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class FieldChangeMixin:
    """
    Model mixin pro ověření zda-li se změnily hodnoty fieldů.
    """

    def save(self, *args, **kwargs):
        # set previous revision before save
        self._previous_revision
        super().save(*args, **kwargs)

    @property
    def _previous_revision(self):
        if not hasattr(self, "_previous_revision_cache"):
            self._previous_revision_cache = self.history.most_recent()
        return self._previous_revision_cache

    def field_has_changed(self, field_name):
        return getattr(self, field_name) != getattr(self._previous_revision, field_name)
