from itertools import zip_longest
from math import ceil

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator, RegexValidator
from markdownx.fields import MarkdownxWidget

from elections.models import Candidate
from organization.models import Team
from people.models import InterestTag, Person, SkillTag, UsernameLock
from profiles.forms import photo_size_validator
from profiles.models import Profile
from sync.connections import keycloak_api

LABEL_SMS_INFO = "Chci dostávat informační SMS."
LABEL_SMS_VOTING = "Chci dostávat SMS upozornění na hlasování."
LABEL_SMS_FOR_CF = "Chci dostávat mimořádné SMS pro členy Celostátního fóra."
LABEL_CONTACT_BY_KOKS = "Můžete mě kontaktovat s možnostmi zapojení se do aktivit Pirátů (pomáhat jako dobrovolník, stát se registrovaným příznivcem, členem, apod.)."
LABEL_CONTACT_FOR_DONATIONS = "Můžete mě kontaktovat s možnostmi podpořit Piráty a pirátské projekty finančním darem."


class InlineRadioSelect(forms.RadioSelect):
    pass


class PhotoInput(forms.ClearableFileInput):
    template_name = "onboarding/_photo_widget.html"


class HomeTeamForm(forms.Form):
    NO_DISTRICT = -1

    region = forms.ModelChoiceField(
        label="krajské sdružení",
        queryset=Team.objects.live().filter(type=Team.Type.KS),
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
        is_candidate=False,
        has_membership_application=False,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        if (
            is_verified
            or is_member_like
            or is_supporter_like
            or has_membership_application
        ):
            self.fields["official_first_name"].required = True
            self.fields["official_last_name"].required = True
            self.fields["birth_date"].required = True

            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            if self.initial["birth_date"]:
                self.fields["birth_date"].disabled = True

        if is_member_like or has_membership_application:
            self.fields["citizenship"].required = True
            if self.initial["citizenship"]:
                self.fields["citizenship"].disabled = True

        if is_candidate:
            self.fields["official_first_name"].required = True
            self.fields["official_last_name"].required = True
            self.fields["birth_date"].required = True
            self.fields["official_sex"].required = True

    def clean(self):
        cleaned_data = super().clean()
        display_first_name = cleaned_data.get("display_first_name")
        display_last_name = cleaned_data.get("display_last_name")

        if (display_first_name and not display_last_name) or (
            not display_first_name and display_last_name
        ):
            msg = "Zadejte zobrazované jméno i příjmení, nebo ani jedno."
            self.add_error("display_first_name", msg)
            self.add_error("display_last_name", msg)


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

    def __init__(
        self,
        *args,
        is_member_like=False,
        is_candidate=False,
        has_membership_application=False,
        has_pirate_email=False,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)

        self.fields["registration_email"].required = True
        self.fields["registration_email"].disabled = True
        self.fields["username"].required = True
        self.fields["username"].disabled = True
        self.fields["permanent_address_name"].help_text = (
            "Nezadávejte své jméno, ale jméno instituce, radnice, apod., pokud tam máte trvalý pobyt."
        )
        self.fields["contact_address_name"].help_text = (
            "Nezadávejte své jméno, ale jméno firmy, instituce, apod., pokud je to součást adresy."
        )

        if is_member_like or has_membership_application or is_candidate:
            self.fields["phone"].required = True
            self.fields["permanent_address_street"].required = True
            self.fields["permanent_address_city"].required = True
            self.fields["permanent_address_zip"].required = True

        if has_pirate_email:
            self.fields["new_contact_email"].disabled = True
            self.fields["contact_email_visibility"].disabled = True

    def clean_permanent_address_name(self):
        value = self.cleaned_data["permanent_address_name"]
        name = f"{self.instance.official_first_name} {self.instance.official_last_name}"
        if value and value.lower() == name.lower():
            raise ValidationError("Nezadávejte své jméno.")
        return value

    def clean_contact_address_name(self):
        value = self.cleaned_data["contact_address_name"]
        name = f"{self.instance.official_first_name} {self.instance.official_last_name}"
        if value and value.lower() == name.lower():
            raise ValidationError("Nezadávejte své jméno.")
        return value


class RegionChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return obj.name.replace("KS ", "")


class RegistrationForm(forms.ModelForm):
    username = forms.CharField(
        label="Uživatelské jméno",
        validators=[RegexValidator(r"^[a-zA-Z\d._]{4,}$")],
        help_text="nejméně 4 znaky, povoleny jsou písmena, čísla, tečka a podtržítko",
    )
    password = forms.CharField(
        label="Heslo",
        widget=forms.PasswordInput,
        validators=[RegexValidator(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{10,}$")],
        help_text="nejméně 10 znaků, alespoň jedno velké, jedno malé písmeno a jedna číslice",
    )
    password_copy = forms.CharField(
        label="Potvrzení hesla",
        widget=forms.PasswordInput,
        validators=[RegexValidator(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)[a-zA-Z\d]{10,}$")],
    )
    home_team = RegionChoiceField(
        label="Kraj kde žijete",
        queryset=Team.objects.live().filter(type=Team.Type.KS),
        empty_label="--- vyberte kraj ---",
        required=False,
    )
    captcha = forms.CharField(label="Příjmení prvního Československého prezidenta?")
    subscribe_newsletter = forms.BooleanField(
        label="Chci dostávat novinky emailem.", required=False, initial=True
    )

    class Meta:
        model = Person
        fields = [
            "username",
            "registration_email",
            "official_first_name",
            "official_last_name",
            "phone",
            "contact_by_koks",
            "contact_for_donations",
            "home_team",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["registration_email"].required = True
        self.fields["official_first_name"].label = "Jméno"
        self.fields["official_last_name"].label = "Příjmení"
        self.fields["contact_by_koks"].label = LABEL_CONTACT_BY_KOKS
        self.initial["contact_by_koks"] = True
        self.fields["contact_for_donations"].label = LABEL_CONTACT_FOR_DONATIONS
        self.initial["contact_for_donations"] = True

    def clean_registration_email(self):
        value = self.cleaned_data["registration_email"].lower()
        for ending in settings.BANNED_REGISTRATION_EMAILS:
            if value.endswith(ending):
                raise ValidationError(f"Email @{ending} nelze použít jako registrační.")

        if Person.objects.filter(registration_email_clean=value).exists():
            raise ValidationError("Email je již zaregistrován. Pokračujte přihlášením.")

        if not keycloak_api.is_email_available(value):
            raise ValidationError("Email je již zaregistrován. Pokračujte přihlášením.")

        return value

    def clean_username(self):
        value = self.cleaned_data["username"]

        for char in (".", "_"):
            if value.startswith(char) or value.endswith(char):
                raise ValidationError(
                    "Nemůže začínat nebo končit tečkou nebo podtržítkem."
                )

        if Person.objects.filter(username_clean=value.lower()).exists():
            raise ValidationError("Uživatelské jméno je obsazeno.")

        if UsernameLock.objects.filter(username_clean=value.lower()).exists():
            raise ValidationError("Uživatelské jméno je obsazeno.")

        if not keycloak_api.is_username_available(value):
            raise ValidationError("Uživatelské jméno je obsazeno.")

        return value

    def clean_captcha(self):
        value = self.cleaned_data["captcha"]
        answer = value.lower()
        if not answer in ["masaryk", "masarik"]:
            raise ValidationError("Chybná odpověď.")
        return value

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_copy = cleaned_data.get("password_copy")

        if password != password_copy:
            self.add_error("password_copy", "Hesla nejsou stejná.")


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            "kind",
            "text_short",
            "text_long",
            "email",
            "phone",
            "facebook_url",
            "twitter_url",
            "instagram_url",
            "web_url",
            "youtube_url",
            "flickr_url",
            "tiktok_url",
            "mastodon_url",
            "photo",
            "calendar_url",
            "calendar_ical_url",
        ]
        widgets = {
            "text_short": forms.Textarea(attrs={"rows": 5, "cols": 40}),
            "text_long": MarkdownxWidget(attrs={"rows": 20, "cols": 40}),
            "photo": PhotoInput(),
            "kind": forms.HiddenInput(),
        }

    def __init__(self, *args, initial_kind=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photo"].validators += [photo_size_validator]
        self.fields["text_short"].validators += [
            MaxLengthValidator(Profile.TEXT_SHORT_MAX_LENGTH)
        ]
        if initial_kind:
            self.initial["kind"] = initial_kind


class ProfileDeleteForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["id"]


class MembershipForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = ["sms_voting", "sms_info", "sms_for_cf"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sms_voting"].label = LABEL_SMS_VOTING
        self.fields["sms_info"].label = LABEL_SMS_INFO
        self.fields["sms_for_cf"].label = LABEL_SMS_FOR_CF


class SupporterForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = ["sms_voting", "sms_info"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["sms_voting"].label = LABEL_SMS_VOTING
        self.fields["sms_info"].label = LABEL_SMS_INFO


class MembershipApplicationForm(forms.ModelForm):
    past_political_membership_details = forms.CharField(
        label="doplňující informace k členství v jiných stranách a hnutích",
        required=False,
    )
    criminal_record_details = forms.CharField(
        label="doplňující informace k trestnímu stíhání a trestným činům",
        required=False,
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
            "applying_first_time",
            "past_political_membership",
            "criminal_record",
            "sms_voting",
            "sms_info",
            "sms_for_cf",
        ]
        widgets = {
            "applying_first_time": InlineRadioSelect(
                choices=[("ano", "ano"), ("ne", "ne")]
            ),
            "past_political_membership": InlineRadioSelect(
                choices=[("ano", "ano"), ("ne", "ne")]
            ),
            "criminal_record": InlineRadioSelect(
                choices=[("ano", "ano"), ("ne", "ne")]
            ),
        }

    def __init__(self, *args, is_verified=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["official_first_name"].required = True
        self.fields["official_last_name"].required = True
        self.fields["birth_date"].required = True
        self.fields["citizenship"].required = True
        self.fields["phone"].required = True
        self.fields["permanent_address_name"].help_text = (
            "Nezadávejte své jméno, ale jméno instituce, radnice, apod., pokud tam máte trvalý pobyt."
        )
        self.fields["permanent_address_street"].required = True
        self.fields["permanent_address_city"].required = True
        self.fields["permanent_address_zip"].required = True
        self.fields["applying_first_time"].required = True
        self.fields["past_political_membership"].required = True
        self.fields["criminal_record"].required = True
        self.fields["criminal_record"].label = (
            "Odsoudil Vás v minulosti soud pravomocně za úmyslný trestný čin, či je proti Vám v současnosti vedeno trestní stíhání?"
        )
        self.fields["sms_voting"].label = LABEL_SMS_VOTING
        self.fields["sms_info"].label = LABEL_SMS_INFO
        self.fields["sms_for_cf"].label = LABEL_SMS_FOR_CF

        self.initial["sms_voting"] = True
        self.initial["sms_info"] = True
        self.initial["sms_for_cf"] = True

        if is_verified:
            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            if self.initial["birth_date"]:
                self.fields["birth_date"].disabled = True

    def clean_past_political_membership(self):
        value = self.cleaned_data["past_political_membership"]
        if value == "ano":
            details = self.data.get("past_political_membership_details", "")
            return f"{value} - {details}"
        return value

    def clean_criminal_record(self):
        value = self.cleaned_data["criminal_record"]
        if value == "ano":
            details = self.data.get("criminal_record_details", "")
            return f"{value} - {details}"
        return value

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.contact_by_koks = True
        instance.save()
        return instance


class SupporterApplicationForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "official_first_name",
            "official_last_name",
            "degree_before_name",
            "degree_after_name",
            "birth_date",
            "phone",
            "sms_voting",
            "sms_info",
        ]

    def __init__(self, *args, is_verified=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["official_first_name"].required = True
        self.fields["official_last_name"].required = True
        self.fields["birth_date"].required = True
        self.fields["sms_voting"].label = LABEL_SMS_VOTING
        self.fields["sms_info"].label = LABEL_SMS_INFO
        self.initial["sms_voting"] = True
        self.initial["sms_info"] = True

        if is_verified:
            self.fields["official_first_name"].disabled = True
            self.fields["official_last_name"].disabled = True
            if self.initial["birth_date"]:
                self.fields["birth_date"].disabled = True

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.contact_by_koks = True
        instance.save()
        return instance


class CreateZulipUserForm(forms.Form):
    is_confirmed = forms.BooleanField(
        label="žádám o vytvoření účtu v Zulipu", required=True
    )


class CandidateDeclarationForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = ["declaration_file"]
        widgets = {"declaration_file": forms.FileInput(attrs={"required": True})}

    def __init__(self, *args, is_verified=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["declaration_file"].label = ""


class CandidateOccupationForm(forms.ModelForm):
    class Meta:
        model = Candidate
        fields = ["occupation"]
        widgets = {"occupation": forms.TextInput(attrs={"required": True})}


class SkillsAndInterestsForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for tag in SkillTag.objects.all():
            field_name = self.skill_field_name(tag)
            self.fields[field_name] = forms.BooleanField(label=tag.name, required=False)

        for tag in InterestTag.objects.all():
            field_name = self.interest_field_name(tag)
            self.fields[field_name] = forms.BooleanField(label=tag.name, required=False)

    @staticmethod
    def skill_field_name(tag):
        return f"skill_{tag.slug}"

    @staticmethod
    def interest_field_name(tag):
        return f"interest_{tag.slug}"

    def get_skill_fields(self):
        names = [name for name in self.fields if name.startswith("skill_")]
        half = ceil(len(names) / 2)
        for name1, name2 in zip_longest(names[:half], names[half:]):
            yield self[name1]
            if name2:
                yield self[name2]

    def get_interest_fields(self):
        names = [name for name in self.fields if name.startswith("interest_")]
        half = ceil(len(names) / 2)
        for name1, name2 in zip_longest(names[:half], names[half:]):
            yield self[name1]
            if name2:
                yield self[name2]

    def get_selected_skill_tags(self):
        names = (name for name in self.cleaned_data if name.startswith("skill_"))
        names = (name for name in names if self.cleaned_data[name] is True)
        slugs = (name[6:] for name in names)
        return SkillTag.objects.filter(slug__in=slugs)

    def get_selected_interest_tags(self):
        names = (name for name in self.cleaned_data if name.startswith("interest_"))
        names = (name for name in names if self.cleaned_data[name] is True)
        slugs = (name[9:] for name in names)
        return InterestTag.objects.filter(slug__in=slugs)


class ConsentsForm(forms.ModelForm):
    class Meta:
        model = Person
        fields = [
            "contact_by_koks",
            "contact_for_donations",
            "sms_info",
            "sms_voting",
            "sms_for_cf",
        ]

    def __init__(
        self,
        *args,
        hide_contact_by_koks=False,
        hide_contact_by_koks_help=None,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.fields["sms_voting"].label = LABEL_SMS_VOTING
        self.fields["sms_info"].label = LABEL_SMS_INFO
        self.fields["sms_for_cf"].label = LABEL_SMS_FOR_CF
        self.fields["contact_by_koks"].label = LABEL_CONTACT_BY_KOKS
        self.fields["contact_for_donations"].label = LABEL_CONTACT_FOR_DONATIONS

        if hide_contact_by_koks:
            self.fields["contact_by_koks"].disabled = True
            self.fields["contact_by_koks"].help_text = hide_contact_by_koks_help
