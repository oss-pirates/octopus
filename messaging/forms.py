from dal import autocomplete
from django import forms

from octopus.utils import ToastUiWidget

from .models import Message

MULTISELECT_HELP_TEXT = "vybrané položky odstraňujte kliknutím na křížek"


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = "__all__"
        widgets = {
            "body": ToastUiWidget(),
            "teams": autocomplete.ModelSelect2Multiple(
                url="admin:team_for_messaging_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "groups": autocomplete.ModelSelect2Multiple(
                url="admin:group_for_messaging_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
            "people": autocomplete.ModelSelect2Multiple(
                url="admin:person_for_messaging_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }

    class Media:
        css = {"all": ("/static/shared/vendor/toastui/toastui-editor.min.css",)}
        js = ("/static/shared/vendor/toastui/toastui-editor-all.min.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "teams" in self.fields:
            self.fields["teams"].help_text = MULTISELECT_HELP_TEXT
        if "groups" in self.fields:
            self.fields["groups"].help_text = MULTISELECT_HELP_TEXT
        if "people" in self.fields:
            self.fields["people"].help_text = MULTISELECT_HELP_TEXT
