from django.contrib.auth.models import Group
from django.db import models
from pirates.models import AbstractUser


class User(AbstractUser):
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
