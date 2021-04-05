from django import forms

from organization.models import Team


class RegionDistrictForm(forms.Form):
    NO_DISTRICT = -1

    region = forms.ModelChoiceField(
        label="krajské sdružení",
        queryset=Team.objects.filter(type=Team.KS),
        empty_label="--- vyberte krajské sdružení ---",
    )
    district = forms.IntegerField(
        label="místní sdružení",
        widget=forms.Select(choices=[(None, "--- nejdříve vyberte kraj ---")]),
    )

    def __init__(self, *args, district_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        if district_choices:
            print("CHOICES")
            self.fields["district"].widget.choices = district_choices
