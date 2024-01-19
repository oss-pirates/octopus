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

        help_texts = {
            "teams": MULTISELECT_HELP_TEXT,
            "groups": MULTISELECT_HELP_TEXT,
            "people": MULTISELECT_HELP_TEXT,
            "by_email": "přijde osobě na kontaktní nebo pirátský nebo registrační email",
            "by_zulip": "přijde osobě přímou (soukromou) zprávou v Zulipu (pokud má Zulip)",
            "by_team_zulip": "přijde do týmového Zulip kanálu (pokud má tým vyplněn Zulip kanál)",
            "by_sms_info": "přijde členům strany a RegP, kteří mají nastaven příjem informačních SMS",
            "by_sms_for_cf": "přijde členům strany, kteří mají nastaven příjem mimořádných SMS pro CF",
            "user_as_email_sender": "pokud není zvoleno, e-maily přijdou od odesílatele „Zprávy od Pirátů“",
            "sms_body": (
                "Maximálně 160 znaků. U zpráv nad 70 znaků se ruší diakritika. "
                "Nedávejte odkaz úplně na konec (iPhone to špatně zobrazí), "
                "přidejte za něj třeba mezeru a tečku."
            ),
        }

        for name, help_text in help_texts.items():
            if name in self.fields:
                self.fields[name].help_text = help_text

    def clean(self):
        cleaned_data = super().clean()

        body = cleaned_data.get("body")
        sms_body = cleaned_data.get("sms_body")
        sms_counter = cleaned_data.get("sms_counter")
        by_sms_for_cf = cleaned_data.get("by_sms_for_cf")
        by_sms_info = cleaned_data.get("by_sms_info")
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

        if by_sms_for_cf and by_sms_info:
            if "by_sms_for_cf" in self.fields:
                self.add_error(
                    "by_sms_for_cf", "Vyber pouze jeden způsob doručení SMS."
                )
            if "by_sms_info" in self.fields:
                self.add_error("by_sms_info", "Vyber pouze jeden způsob doručení SMS.")

        if sms_body and not any((by_sms_info, by_sms_for_cf)):
            if "by_sms_for_cf" in self.fields:
                self.add_error(
                    "by_sms_for_cf",
                    "Pro vyplněný obsah SMS je třeba vybrat způsob doručení SMS.",
                )
            if "by_sms_info" in self.fields:
                self.add_error(
                    "by_sms_info",
                    "Pro vyplněný obsah SMS je třeba vybrat způsob doručení SMS.",
                )

        if not sms_body and any((by_sms_info, by_sms_for_cf)):
            if "sms_body" in self.fields:
                self.add_error(
                    "sms_body", "Je vybráno doručení SMS ale chybí obsah SMS."
                )

        if not body and any((by_email, by_zulip, by_team_zulip)):
            self.add_error(
                "body",
                "Je vybráno doručení emailem nebo Zulipem ale chybí obsah zprávy.",
            )

        if not sms_counter and any((by_sms_info, by_sms_for_cf)):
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
