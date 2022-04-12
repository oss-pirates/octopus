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
            "text_short": forms.Textarea(
                attrs={"rows": 5, "cols": 40, "class": "vLargeTextField"}
            ),
            "text_long": OctopusAdminMarkdownxWidget(attrs={"rows": 20, "cols": 40}),
        }

    def __init__(self, *args, initial_kind=None, **kwargs):
        super().__init__(*args, **kwargs)
        if "photo" in self.fields:
            self.fields["photo"].validators += [photo_size_validator]
        if "text_short" in self.fields:
            self.fields["text_short"].validators += [
                MaxLengthValidator(Profile.TEXT_SHORT_MAX_LENGTH)
            ]
