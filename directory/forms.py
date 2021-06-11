import re

from django import forms
from django.core.exceptions import ValidationError


class SearchForm(forms.Form):
    q = forms.CharField(label="hledej")

    def clean_q(self):
        value = self.cleaned_data["q"]
        words = re.findall(r"(\b\w+)", value)
        if any(len(word) < 3 for word in words):
            raise ValidationError("Hledaná slova musejí mít alespoň tři znaky.")
        return value
