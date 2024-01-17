from dal import autocomplete
from django import forms

from octopus.utils import ToastUiWidget

from .models import Message, SmsCounter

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
            "sms_body": forms.Textarea(attrs={"rows": 3, "cols": 120}),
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
        if "sms_body" in self.fields:
            self.fields["sms_body"].help_text = (
                "Maximálně 160 znaků. U zpráv nad 70 znaků se ruší diakritika. "
                "Nedávejte odkaz úplně na konec (iPhone to špatně zobrazí), "
                "přidejte za něj třeba mezeru a tečku."
            )

    def clean(self):
        cleaned_data = super().clean()

        body = cleaned_data.get("body")
        sms_body = cleaned_data.get("sms_body")
        sms_counter = cleaned_data.get("sms_counter")
        by_sms_for_cf = cleaned_data.get("by_sms_for_cf")
        by_sms_informations = cleaned_data.get("by_sms_informations")
        by_email = cleaned_data.get("by_email")
        by_zulip = cleaned_data.get("by_zulip")
        by_team_zulip = cleaned_data.get("by_team_zulip")

        if not any((body, sms_body)):
            if "sms_body" in self.fields:
                self.add_error(
                    "body", "Je třeba vyplnit obsah zprávy a/nebo obsah SMS."
                )
                self.add_error(
                    "sms_body", "Je třeba vyplnit obsah zprávy a/nebo obsah SMS."
                )
            else:
                self.add_error("body", "Je třeba vyplnit obsah zprávy.")

        if by_sms_for_cf and by_sms_informations:
            if "by_sms_for_cf" in self.fields:
                self.add_error(
                    "by_sms_for_cf", "Vyber pouze jeden způsob doručení SMS."
                )
            if "by_sms_informations" in self.fields:
                self.add_error(
                    "by_sms_informations", "Vyber pouze jeden způsob doručení SMS."
                )

        if sms_body and not any((by_sms_informations, by_sms_for_cf)):
            if "by_sms_for_cf" in self.fields:
                self.add_error(
                    "by_sms_for_cf",
                    "Pro vyplněný obsah SMS je třeba vybrat způsob doručení SMS.",
                )
            if "by_sms_informations" in self.fields:
                self.add_error(
                    "by_sms_informations",
                    "Pro vyplněný obsah SMS je třeba vybrat způsob doručení SMS.",
                )

        if not sms_body and any((by_sms_informations, by_sms_for_cf)):
            if "sms_body" in self.fields:
                self.add_error(
                    "sms_body", "Je vybráno doručení SMS ale chybí obsah SMS."
                )

        if not body and any((by_email, by_zulip, by_team_zulip)):
            self.add_error(
                "body",
                "Je vybráno doručení emailem nebo Zulipem ale chybí obsah zprávy.",
            )

        if not sms_counter and any((by_sms_informations, by_sms_for_cf)):
            if "sms_counter" in self.fields:
                self.add_error(
                    "sms_counter",
                    "Je vybráno doručení SMS ale chybí počítadlo nákladů SMS.",
                )


class SmsCounterForm(forms.ModelForm):
    class Meta:
        model = SmsCounter
        fields = "__all__"
        widgets = {
            "team": autocomplete.ModelSelect2(
                url="admin:team_with_parent_autocomplete",
                attrs={"data-html": True, "class": "wide-input"},
            ),
        }
