from django.db import models

from .person import Person


class UsernameLock(models.Model):
    username = models.CharField("uživatelské jméno", max_length=255, unique=True)
    # lowercase kopie kvůli unikátnosti
    username_clean = models.CharField(
        "čisté uživatelské jméno", max_length=255, unique=True
    )
    note = models.TextField("poznámka", null=True, blank=True)
    created_at = models.DateTimeField("vytvořeno", auto_now_add=True)
    person = models.ForeignKey(
        "people.Person",
        verbose_name="původní majitel",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )
    email_account = models.ForeignKey(
        "emails.EmailAccount",
        verbose_name="emailový účet",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
    )

    class Meta:
        verbose_name = "obsazený username"
        verbose_name_plural = "obsazená username"
        ordering = ("username_clean",)

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        self.username_clean = self.username.lower()

        if Person.objects.filter(username_clean=self.username_clean).exists():
            raise ValueError("Username already taken by Person.")

        super().save(*args, **kwargs)
