from django import forms


class VerificationApplicationProcessForm(forms.Form):
    degree_before_name = forms.CharField(label="tituly před jménem", required=False)
    official_first_name = forms.CharField(label="úřední jména", required=True)
    official_last_name = forms.CharField(label="úřední příjmení", required=True)
    degree_after_name = forms.CharField(label="tituly za jménem", required=False)
    birth_date = forms.DateField(label="datum narození", required=True)
    # k ničemu se nepoužívá, jen snižuje riziko podvodu
    identity_code = forms.CharField(
        label="první a poslední číslo či znak z dokladu totožnosti", required=True
    )
    values_are_correct = forms.BooleanField(
        label="údaje souhlasí s dokladem totožnosti", initial=False, required=True
    )
    provided_secret_key = forms.IntegerField(label="ověřovací kód", required=True)


class SupporterApplicationProcessForm(forms.Form):
    values_are_correct = forms.BooleanField(
        label="ověřil*a jsem že osoba zná a podporuje ideové cíle strany",
        initial=False,
        required=True,
    )


class SupporterApplicationRejectForm(forms.Form):
    rejection_reason = forms.CharField(
        label="odůvodnění zamítnutí",
        required=True,
        widget=forms.Textarea(attrs={"class": "wide-input"}),
        help_text="Dle Stanov čl. 3 (3) je nutné zamítnutí registrace příznivce zdůvodnit.",
    )


class MembershipApplicationProcessForm(forms.Form):
    values_are_correct = forms.BooleanField(
        label="potvrzuji že osoba splňuje podmínky členství dle stanov",
        initial=False,
        required=True,
    )
    acceptation_url = forms.URLField(
        label="odkaz na zápis či jednání o přijetí",
        required=True,
        widget=forms.TextInput(attrs={"class": "wide-input"}),
    )


class MembershipApplicationConfirmForm(forms.Form):
    values_are_correct = forms.BooleanField(
        label="potvrzuji že všechny náležitosti pro přijetí člena jsou v pořádku",
        initial=False,
        required=True,
    )


class MembershipApplicationRejectForm(forms.Form):
    acceptation_url = forms.URLField(
        label="odkaz na zápis či jednání o zamítnutí",
        required=True,
        widget=forms.TextInput(attrs={"class": "wide-input"}),
    )
    rejection_reason = forms.CharField(
        label="odůvodnění zamítnutí",
        required=True,
        widget=forms.Textarea(attrs={"class": "wide-input"}),
        help_text="Dle Stanov čl. 3 (3) je nutné zamítnutí přihlášky zdůvodnit.",
    )
