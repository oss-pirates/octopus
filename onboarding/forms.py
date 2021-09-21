from django import forms
from django.core.exceptions import ValidationError
from markdownx.fields import MarkdownxFormField

from organization.models import Team
from people.models import Person
from profiles.models import Profile

PHOTO_UPLOAD_LIMIT = 2 * 1024 * 1024

STREET_HELP_TEXT = "ulice a číslo popisné/orientační"


def photo_size_validator(value):
    if value.size > PHOTO_UPLOAD_LIMIT:
        raise ValidationError("Fotografie je větší než limit 2MB.")


class InlineRadioSelect(forms.RadioSelect):
    pass


class PhotoInput(forms.ClearableFileInput):
    template_name = "onboarding/_photo_widget.html"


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

    def __init__(
        self,
        *args,
        is_verified=False,
        is_member_like=False,
        is_supporter_like=False,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        if is_verified or is_member_like or is_supporter_like:
            self.fields["official_first_name"].required = True
            self.fields["official_last_name"].required = True
            self.fields["birth_date"].required = True

            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            self.fields["degree_before_name"].disabled = True
            self.fields["degree_after_name"].disabled = True
            if self.initial["birth_date"]:
                self.fields["birth_date"].disabled = True

        if is_member_like:
            self.fields["citizenship"].required = True
            if self.initial["citizenship"]:
                self.fields["citizenship"].disabled = True


class ContactsForm(forms.ModelForm):
    new_contact_email = forms.EmailField(label="Kontaktní email", required=False)

    class Meta:
        model = Person
        fields = [
            "username",
            "registration_email",
            "new_contact_email",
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
            "contact_address_is_same",
        ]

    def __init__(self, *args, is_member_like=False, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["registration_email"].required = True
        self.fields["registration_email"].disabled = True
        self.fields["username"].required = True
        self.fields["username"].disabled = True

        self.fields["permanent_address_street"].help_text = STREET_HELP_TEXT
        self.fields["contact_address_street"].help_text = STREET_HELP_TEXT

        if is_member_like:
            self.fields["phone"].required = True

            self.fields["permanent_address_street"].required = True
            self.fields["permanent_address_city"].required = True
            self.fields["permanent_address_zip"].required = True

            if all(
                (
                    self.initial["permanent_address_street"],
                    self.initial["permanent_address_city"],
                    self.initial["permanent_address_zip"],
                )
            ):
                self.fields["permanent_address_name"].disabled = True
                self.fields["permanent_address_street"].disabled = True
                self.fields["permanent_address_city"].disabled = True
                self.fields["permanent_address_zip"].disabled = True


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            "kind",
            "text_short",
            "text_why",
            "text_long",
            "email",
            "phone",
            "facebook_url",
            "twitter_url",
            "instagram_url",
            "photo",
            "office_name",
            "office_street",
            "office_city",
            "office_zip",
            "office_country",
        ]
        widgets = {
            "text_short": MarkdownxFormField(),
            "text_why": MarkdownxFormField(),
            "text_long": MarkdownxFormField(),
            "photo": PhotoInput(),
        }

    def __init__(self, *args, kind_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photo"].validators += [photo_size_validator]
        if kind_choices:
            self.fields["kind"].choices = kind_choices


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = ["sms_notifications"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields[
            "sms_notifications"
        ].label = "Chci dostávat SMS upozornění na hlasování"


class MembershipApplicationForm(forms.ModelForm):
    applying_first_time = forms.CharField(
        label="Ucházíte se o členství u Pirátů poprvé?", required=True
    )
    past_political_membership = forms.CharField(
        label="Byl/a jste v minulosti členem jiné politické strany? Pokud ano, kdy a jaké?",
        required=True,
    )
    criminal_record = forms.CharField(
        label=(
            "Odsoudil Vás v minulosti soud pravomocně za úmyslný trestný čin, či je proti"
            " Vám v současnosti vedeno trestní stíhání? Pokud ano, z jakého důvodu?"
        ),
        required=True,
    )

    class Meta:
        model = Person
        fields = [
            "official_first_name",
            "official_last_name",
            "degree_before_name",
            "degree_after_name",
            "birth_date",
            "citizenship",
            "occupation",
            "phone",
            "permanent_address_name",
            "permanent_address_street",
            "permanent_address_city",
            "permanent_address_zip",
            "contact_address_name",
            "contact_address_street",
            "contact_address_city",
            "contact_address_zip",
            "contact_address_is_same",
            "knowledge",
        ]

    def __init__(self, *args, is_verified=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["official_first_name"].required = True
        self.fields["official_last_name"].required = True
        self.fields["birth_date"].required = True
        self.fields["citizenship"].required = True
        self.fields["phone"].required = True
        self.fields["permanent_address_street"].required = True
        self.fields["permanent_address_city"].required = True
        self.fields["permanent_address_zip"].required = True

        self.fields["permanent_address_street"].help_text = STREET_HELP_TEXT
        self.fields["contact_address_street"].help_text = STREET_HELP_TEXT

        if is_verified:
            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            self.fields["degree_before_name"].disabled = True
            self.fields["degree_after_name"].disabled = True
            if self.initial["birth_date"]:
                self.fields["birth_date"].disabled = True
