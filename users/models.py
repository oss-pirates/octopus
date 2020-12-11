from django.contrib.auth.models import Group
from django.db import models
from pirates.models import AbstractUser

from .config import GROUPS


class User(AbstractUser):
    """
    Custom User model.

    Django Group na oprávnění se používají tak, že v `User.groups` je právě
    jedna aktivní Group. A v `User.available_groups` jsou jedna nebo více Group,
    které má uživatel dostupné.

    `User.available_groups` nastavuje receiver `signals.set_user_groups`
    navěšený na signal `pirates.signals.post_login`.

    Pokud má uživatel více `available_groups`, může si měnit aktivní Group přes
    view `octopus.views.UserGroupsChangeView`.
    """

    available_groups = models.ManyToManyField(
        Group,
        verbose_name="dostupné skupiny oprávnění",
        blank=True,
        related_name="+",
    )

    # for admin interface
    def get_username(self):
        return str(self)

    def get_active_group(self):
        return self.groups.all().first()

    def has_multiple_groups(self):
        return self.available_groups.count() > 1

    def get_active_group_config(self):
        group = self.get_active_group()
        return GROUPS[group.name]
