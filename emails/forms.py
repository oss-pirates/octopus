from itertools import combinations

from dal import autocomplete
from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError

from octopus.forms import HistoryForm
from people.models import Person

from .models import EmailAccount, EmailDomain


class EmailAccountForm(HistoryForm):
    quota_gb = forms.FloatField(label="kvóta v GB", min_value=0.5, required=False)

    class Meta(HistoryForm.Meta):
        model = EmailAccount
        fields = "__all__"
        widgets = {
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "group": autocomplete.ModelSelect2(
                url="admin:group_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "account": autocomplete.ModelSelect2(
                url="admin:email_account_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not self.instance.id and "has_smtp" in self.fields:
            self.fields["has_smtp"].help_text = (
                "schránky a odesílací účty dostanou přístup na SMTP vždy"
            )

        if self.instance:
            quota = self.instance.quota
        else:
            quota = EmailAccount._meta.get_field_by_name("quota").default
        self.fields["quota_gb"].initial = quota / 1024 / 1024 / 1024

        if self.instance and self.instance.type == EmailAccount.Type.MAILBOX:
            self.fields["quota_gb"].required = True

    def clean(self):
        cleaned_data = super().clean()
        person = cleaned_data.get("person")
        email = cleaned_data.get("email")
        account = cleaned_data.get("account")
        type = cleaned_data.get("type")
        group = cleaned_data.get("group")
        is_system = cleaned_data.get("is_system")
        alias_targets = cleaned_data.get("alias_targets")

        if not any((person, group, is_system, account)):
            msg = "Vyber osobu, skupinu, manuální účet nebo emailový účet."
            self.add_error("person", msg)
            self.add_error("group", msg)
            self.add_error("is_system", msg)
            self.add_error("account", msg)

        if any(
            a and b for a, b in combinations((person, group, is_system, account), 2)
        ):
            msg = "Vyber osobu, skupinu, manuální účet nebo emailový účet, ale ne zároveň."
            self.add_error("person", msg)
            self.add_error("group", msg)
            self.add_error("is_system", msg)
            self.add_error("account", msg)

        if email.endswith(settings.EMAIL_DOMAIN):
            username = email.split("@")[0]
            owner = Person.objects.filter(username_clean=username.lower()).first()
            if owner and owner != person:
                self.add_error(
                    "email",
                    "Email obsahuje uživatelské jméno, které nepatří vybrané osobě.",
                )

        if account and type == EmailAccount.Type.MAILBOX:
            self.add_error("account", "Nelze vytvářet schránky pro jiné emailové účty.")

        if type == EmailAccount.Type.SENDER and not is_system:
            msg = "Odesílací účty mohou být jen manuální."
            if person:
                self.add_error("person", msg)
            if group:
                self.add_error("group", msg)
            if account:
                self.add_error("account", msg)

        if (
            type == EmailAccount.Type.ALIAS
            and is_system
            and "alias_targets" in self.fields
            and not alias_targets
        ):
            self.add_error("alias_targets", "Je třeba vyplnit cíle pro alias.")

        if account and account.id == self.instance.id:
            self.add_error("account", "Nelze vytvářet účty pro sebe sama.")

    def clean_email(self):
        value = self.cleaned_data["email"].lower()
        domain_names = EmailDomain.objects.filter(is_active=True).values_list(
            "name", flat=True
        )
        for domain in domain_names:
            if value.endswith(domain):
                break
        else:
            raise ValidationError("Doména neodpovídá námi spravovaným doménám.")
        return value

    def clean_allowed_send_as(self):
        value = self.cleaned_data["allowed_send_as"]
        return [email for email in value if email.strip()]

    def clean_alias_targets(self):
        value = self.cleaned_data["alias_targets"]
        return [email for email in value if email.strip()]
