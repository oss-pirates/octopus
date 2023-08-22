from dal import autocomplete
from django.core.exceptions import ValidationError

from octopus.forms import HistoryForm

from .models import EmailAccount, EmailDomain


class EmailAccountForm(HistoryForm):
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
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "has_smtp" in self.fields:
            self.fields["has_smtp"].help_text = "schránky dostanou přístup na SMTP vždy"

    def clean(self):
        cleaned_data = super().clean()
        person = cleaned_data.get("person")
        group = cleaned_data.get("group")

        if person is None and group is None:
            self.add_error("person", "Vyber osobu nebo skupinu.")
            self.add_error("group", "Vyber osobu nebo skupinu.")

        if person is not None and group is not None:
            self.add_error("person", "Vyber osobu nebo skupinu, ale ne zároveň.")
            self.add_error("group", "Vyber osobu nebo skupinu, ale ne zároveň.")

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
