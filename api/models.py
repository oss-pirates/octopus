import secrets
from functools import partial

from django.db import models
from django_jsonform.models.fields import ArrayField

generate_token = partial(secrets.token_urlsafe, 50)


class ApiToken(models.Model):
    """
    Model na API tokeny pro authorizaci.
    """

    PERSON_EMAIL = "person.email"
    GROUP_REJMAN_CODE = "group.rejman_code"

    SCOPE_CHOICES = (PERSON_EMAIL, GROUP_REJMAN_CODE)

    token = models.CharField(
        max_length=70, unique=True, db_index=True, default=generate_token
    )
    name = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    scopes = ArrayField(models.CharField(max_length=50), blank=True)

    class Meta:
        verbose_name = "API Token"
        verbose_name_plural = "API Tokens"
        ordering = ("name",)

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        for scope in self.scopes:
            if scope not in self.SCOPE_CHOICES:
                raise ValueError(f"Contains undefined scope '{scope}'")
        super().save(*args, **kwargs)
