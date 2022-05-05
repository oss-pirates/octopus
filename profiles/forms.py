from dal import autocomplete, forward
from django import forms
from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator

from octopus.utils import OctopusAdminMarkdownxWidget

from .models import Profile

PHOTO_UPLOAD_LIMIT = 2 * 1024 * 1024


def photo_size_validator(value):
    if value.size > PHOTO_UPLOAD_LIMIT:
        raise ValidationError("Fotografie je větší než limit 2MB.")


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = "__all__"
        widgets = {
            "person": autocomplete.ModelSelect2(
                url="admin:person_with_team_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
                forward=(forward.Const(True, "limit_people"),),
            ),
            "text_short": forms.Textarea(
                attrs={"rows": 5, "cols": 40, "class": "vLargeTextField"}
            ),
            "text_long": OctopusAdminMarkdownxWidget(attrs={"rows": 20, "cols": 40}),
        }

    def __init__(self, *args, initial_kind=None, **kwargs):
        super().__init__(*args, **kwargs)
        if "kind" in self.fields:
            self.fields["kind"].choices = [
                (Profile.Kind.POLITICAL.value, Profile.Kind.POLITICAL.label),
                (Profile.Kind.PIRATE.value, Profile.Kind.PIRATE.label),
            ]
        if "photo" in self.fields:
            self.fields["photo"].validators += [photo_size_validator]
        if "text_short" in self.fields:
            self.fields["text_short"].validators += [
                MaxLengthValidator(Profile.TEXT_SHORT_MAX_LENGTH)
            ]

    def clean(self):
        cleaned_data = super().clean()
        if not self.instance.id:
            kind = cleaned_data.get("kind")
            person = cleaned_data.get("person")
            profile = person.profile_set.live().filter(kind=kind).first()
            if profile:
                msg = f"osoba již má {profile.get_kind_display()} medailonek"
                self.add_error("kind", msg)
