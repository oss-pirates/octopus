from django import forms

from .models import ApiToken


class ApiTokenForm(forms.ModelForm):
    class Meta:
        model = ApiToken
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()

        scopes = cleaned_data.get("scopes")

        for scope in scopes:
            if scope not in ApiToken.SCOPE_CHOICES:
                self.add_error("scopes", f"Obsahuje nedefinovaný scope '{scope}'")
