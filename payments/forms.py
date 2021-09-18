from dal import autocomplete
from django import forms

from people.models import Person


class PaymentPairingForm(forms.Form):
    person = forms.ModelChoiceField(
        label="osoba",
        queryset=Person.objects.all(),
        widget=autocomplete.ModelSelect2(
            url="admin:person_extended_autocomplete",
            attrs={"class": "wide-input", "data-html": True},
        ),
    )


class PaymentReturnForm(forms.Form):
    pass
