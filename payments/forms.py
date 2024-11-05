from dal import autocomplete
from django import forms

from octopus.forms import HistoryForm
from people.models import Person

from .models import Payment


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


class PaymentIgnoreForm(forms.Form):
    pass


class PaymentUnpairingForm(forms.Form):
    pass


class HistoryPaymentForm(HistoryForm):
    class Meta(HistoryForm.Meta):
        model = Payment
