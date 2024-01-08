import logging

from django.contrib.auth.models import Group as AuthGroup
from django.contrib.postgres.lookups import Unaccent
from django.db import models
from pirates.models import AbstractUser

from people.models import Person

from .config import AUTH_GROUPS

logger = logging.getLogger()


class User(AbstractUser):
    """
    Custom User model.

    Django AuthGroup na oprávnění se používají tak, že v `User.groups` je právě
    jedna aktivní AuthGroup. A v `User.available_groups` jsou jedna nebo více
    AuthGroup, které má uživatel dostupné.

    `User.available_groups` nastavuje receiver `signals._reset_user_auth_groups`
    navěšený na signal `pirates.signals.post_login`.

    Pokud má uživatel více `available_groups`, může si měnit aktivní AuthGroup
    přes view `octopus.views.UserAuthGroupsChangeView`.
    """

    available_groups = models.ManyToManyField(
        AuthGroup,
        verbose_name="dostupné skupiny oprávnění",
        blank=True,
        related_name="+",
    )
    # Person se stejným sso_id
    person = models.ForeignKey(Person, on_delete=models.CASCADE, blank=True, null=True)

    class Meta(AbstractUser.Meta):
        ordering = ("last_name", "first_name")

    # for admin interface
    def get_username(self):
        return str(self)

    def get_active_group(self):
        if not hasattr(self, "_active_group"):
            self._active_group = self.groups.all().first()
        return self._active_group

    def get_available_groups(self):
        return self.available_groups.order_by(Unaccent("name"))

    def set_active_group(self, group):
        self.groups.set([group])
        self._active_group = group

    def has_multiple_groups(self):
        return self.available_groups.count() > 1

    def get_active_group_config(self):
        group = self.get_active_group()
        return AUTH_GROUPS[group.name] if group else None

    def get_active_regions(self):
        gconfig = self.get_active_group_config()
        if not hasattr(self, "_active_regions"):
            self._active_regions = {}
        if gconfig.name not in self._active_regions:
            self._active_regions[gconfig.name] = gconfig.get_user_regions(self)
        return self._active_regions[gconfig.name]

    def get_active_districts(self):
        gconfig = self.get_active_group_config()
        if not hasattr(self, "_active_districts"):
            self._active_districts = {}
        if gconfig.name not in self._active_districts:
            self._active_districts[gconfig.name] = gconfig.get_user_districts(self)
        return self._active_districts[gconfig.name]

    def save(self, *args, **kwargs):
        if not self.person:
            try:
                self.person = Person.objects.get(keycloak_id=self.sso_id)
            except Person.DoesNotExist:
                logger.warning("Missing Person with Keycloak ID: %s", self.sso_id)
        super().save(*args, **kwargs)
