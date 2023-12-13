from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist


def running_in_octopus_admin():
    return settings.PROJECT_NAME == "pj_octopus"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class FieldChangeMixin:
    """
    Model mixin pro ověření zda-li se změnily hodnoty fieldů.

    Je třeba podědit před models.Model.
    """

    def save(self, *args, **kwargs):
        # clear previous revision cache when calling save() after field_has_changed()
        if hasattr(self, "_previous_revision_dirty"):
            del self._previous_revision_cache
            del self._previous_revision_dirty

        # cache previous revision before save
        self._previous_revision

        super().save(*args, **kwargs)

    @property
    def _previous_revision(self):
        # cache revision in attribute for multiple calls of field_has_changed()
        # during one save() call
        if not hasattr(self, "_previous_revision_cache"):
            try:
                self._previous_revision_cache = self.history.most_recent()
            except ObjectDoesNotExist:
                self._previous_revision_cache = None
        return self._previous_revision_cache

    def field_has_changed(self, field_name):
        # set mark for dirty cache
        self._previous_revision_dirty = True

        if self._previous_revision is None:
            return True
        return getattr(self, field_name) != getattr(self._previous_revision, field_name)
