from django import forms
from django.core.validators import MaxLengthValidator

from .models import Person


class HistoryPersonForm(forms.ModelForm):
    history_change_reason = forms.CharField(
        label="Důvod úpravy (do historie)",
        required=False,
        # když nastavím max_length=100 tak to z neznámého důvodu ořezává místo
        # validace délky, proto je tu ručně přidán validátor
        validators=[MaxLengthValidator(100)],
        widget=forms.TextInput(attrs={"size": "125"}),
    )

    def save(self, commit=True):
        instance = super().save(commit=commit)
        instance._change_reason = self.cleaned_data.get("history_change_reason", "")
        return instance

    class Meta:
        model = Person
        fields = "__all__"
