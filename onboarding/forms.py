from django import forms

from organization.models import Team
from people.models import Person


class InlineRadioSelect(forms.RadioSelect):
    pass


class HomeTeamForm(forms.Form):
    NO_DISTRICT = -1

    region = forms.ModelChoiceField(
        label="krajské sdružení",
        queryset=Team.objects.live().filter(type=Team.KS),
        empty_label="--- vyberte krajské sdružení ---",
    )
    district = forms.IntegerField(
        label="místní sdružení",
        widget=forms.Select(choices=[(None, "--- nejdříve vyberte kraj ---")]),
    )

    def __init__(self, *args, district_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        if district_choices:
            self.fields["district"].widget.choices = district_choices


class PersonalDetailsForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "official_first_name",
            "official_last_name",
            "display_first_name",
            "display_last_name",
            "degree_before_name",
            "degree_after_name",
            "birth_date",
            "official_sex",
            "gender",
            "citizenship",
        ]
        widgets = {
            "official_sex": InlineRadioSelect(),
            "gender": InlineRadioSelect(),
        }

    def __init__(self, is_verified=False, is_member=False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if is_verified or is_member:
            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            self.fields["degree_before_name"].disabled = True
            self.fields["degree_after_name"].disabled = True
            self.fields["birth_date"].disabled = True


class ContactsForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "username",
            "registration_email",
            "contact_email",
            "contact_email_visibility",
            "phone",
            "phone_visibility",
            "databox_id",
            "databox_id_visibility",
            "permanent_address_name",
            "permanent_address_street",
            "permanent_address_city",
            "permanent_address_zip",
            "contact_address_name",
            "contact_address_street",
            "contact_address_city",
            "contact_address_zip",
            "contact_address_visibility",
        ]

    def __init__(self, is_member=False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].disabled = True
        self.fields["registration_email"].disabled = True
        if is_member:
            self.fields["permanent_address_name"].disabled = True
            self.fields["permanent_address_street"].disabled = True
            self.fields["permanent_address_city"].disabled = True
            self.fields["permanent_address_zip"].disabled = True
