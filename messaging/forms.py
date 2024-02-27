from dal import autocomplete
from django import forms
from django.core.exceptions import ValidationError
from django.utils.timezone import now

from octopus.utils import ToastUiWidget
from sync.connections import helios_api

from .models import Message, MessageTemplate, SmsCounter, VotingMessage

MULTISELECT_HELP_TEXT = "vybrané položky odstraňujte kliknutím na křížek"
SUBJECT_HELP_TEXT = "použije se jako předmět e-mailu, v Zulipu, apod., nebo jen k rozlišení zpráv v Chobotnici"
SMS_BODY_HELP_TEXT = (
    "Maximálně 160 znaků. U zpráv nad 70 znaků se ruší diakritika. Nedávejte odkaz "
    "úplně na konec (iPhone to špatně zobrazí), přidejte za něj třeba mezeru a tečku."
)


class MessageFormBase(forms.ModelForm):
    class Meta:
        fields = "__all__"
        widgets = {
            "subject": forms.TextInput(attrs={"class": "wide-input"}),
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
            "target_voters": forms.RadioSelect(),
            "target_voters_sms": forms.RadioSelect(),
        }

    class Media:
        css = {"all": ("/static/shared/vendor/toastui/toastui-editor.min.css",)}
        js = ("/static/shared/vendor/toastui/toastui-editor-all.min.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        help_texts = {
            "subject": SUBJECT_HELP_TEXT,
            "teams": MULTISELECT_HELP_TEXT,
            "groups": MULTISELECT_HELP_TEXT,
            "people": MULTISELECT_HELP_TEXT,
            "by_email": "přijde osobě na kontaktní nebo pirátský nebo registrační e-mail",
            "by_zulip": "přijde osobě přímou (soukromou) zprávou v Zulipu",
            "by_team_zulip": "přijde do týmového Zulip kanálu (pokud má tým vyplněn Zulip kanál)",
            "by_sms_info": "přijde osobám, které mají nastaven příjem informačních SMS",
            "by_sms_for_cf": "přijde členům strany, kteří mají nastaven příjem mimořádných SMS pro CF",
            "by_sms_voting": "přijde členům strany a RegP, kteří mají nastaven příjem SMS upozornění na hlasování",
            "user_as_email_sender": "pokud není zvoleno, e-maily přijdou od odesílatele „Zprávy od Pirátů“",
            "sms_body": SMS_BODY_HELP_TEXT,
            "schedule_send_at": "Ponechte nevyplněné pro okamžité odeslání.",
            "sms_schedule_send_at": "Ponechte nevyplněné pro odeslání společně se zprávou.",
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
        by_sms_voting = cleaned_data.get("by_sms_voting")
        by_email = cleaned_data.get("by_email")
        by_zulip = cleaned_data.get("by_zulip")
        by_team_zulip = cleaned_data.get("by_team_zulip")

        if not body and any((by_email, by_zulip, by_team_zulip)):
            if "body" in self.fields:
                self.add_error(
                    "body",
                    "Je vybráno doručení e-mailem nebo Zulipem ale chybí obsah zprávy.",
                )

        if body and not any((by_email, by_zulip, by_team_zulip)):
            if "by_email" in self.fields:
                self.add_error(
                    "by_email",
                    "Pro vyplněný obsah je třeba vybrat alespoň jeden způsob doručení.",
                )
            if "by_zulip" in self.fields:
                self.add_error(
                    "by_zulip",
                    "Pro vyplněný obsah je třeba vybrat alespoň jeden způsob doručení.",
                )
            if "by_team_zulip" in self.fields:
                self.add_error(
                    "by_team_zulip",
                    "Pro vyplněný obsah je třeba vybrat alespoň jeden způsob doručení.",
                )

        if sms_body and not any((by_sms_info, by_sms_for_cf, by_sms_voting)):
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
            if "by_sms_voting" in self.fields:
                self.add_error(
                    "by_sms_voting",
                    "Pro vyplněný obsah SMS je třeba vybrat způsob doručení SMS.",
                )

        if not sms_body and any((by_sms_info, by_sms_for_cf, by_sms_voting)):
            if "sms_body" in self.fields:
                self.add_error(
                    "sms_body", "Je vybráno doručení SMS ale chybí obsah SMS."
                )

        if not sms_counter and any((by_sms_info, by_sms_for_cf, by_sms_voting)):
            if "sms_counter" in self.fields:
                self.add_error(
                    "sms_counter",
                    "Je vybráno doručení SMS ale chybí počítadlo nákladů SMS.",
                )

        return cleaned_data

    def clean_schedule_send_at(self):
        value = self.cleaned_data["schedule_send_at"]
        if value and value < now():
            raise ValidationError("Plánované odeslání musí být v budoucnu.")
        return value

    def clean_body(self):
        value = self.cleaned_data["body"]
        return ToastUiWidget.clean_content(value)


class MessageForm(MessageFormBase):
    class Meta(MessageFormBase.Meta):
        model = Message

    def clean(self):
        cleaned_data = super().clean()

        body = cleaned_data.get("body")
        sms_body = cleaned_data.get("sms_body")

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


class VotingMessageForm(MessageFormBase):
    election_uuid = forms.ChoiceField(
        label="Hlasování", required=False, widget=autocomplete.ListSelect2()
    )
    template = forms.ModelChoiceField(
        label="šablona",
        required=False,
        queryset=MessageTemplate.objects.filter(type=MessageTemplate.Type.VOTING),
        initial=lambda: MessageTemplate.objects.filter(
            type=MessageTemplate.Type.VOTING
        ).first(),
        widget=forms.RadioSelect(),
    )

    class Meta(MessageForm.Meta):
        model = VotingMessage

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "election_uuid" in self.fields and not self.fields["election_uuid"].disabled:
            self.fields["election_uuid"].choices = self.get_election_choices()
            self.fields["election_uuid"].required = True
            self.fields["election_uuid"].help_text = (
                "Ve výběru je 100 nejnovějších hlasování z Heliosu."
            )

    def get_election_choices(self):
        elections = helios_api.get_elections()["elections"]
        return [(el["uuid"], el["name"]) for el in elections]

    def clean(self):
        cleaned_data = super().clean()

        body = cleaned_data.get("body")
        sms_body = cleaned_data.get("sms_body")

        if self.instance.id and not any((body, sms_body)):
            if "sms_body" in self.fields:
                self.add_error(
                    "body", "Je třeba vyplnit obsah zprávy a/nebo obsah SMS."
                )
                self.add_error(
                    "sms_body", "Je třeba vyplnit obsah zprávy a/nebo obsah SMS."
                )
            else:
                self.add_error("body", "Je třeba vyplnit obsah zprávy.")

        print(self.errors)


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


class MessageTemplateForm(forms.ModelForm):
    class Meta:
        model = MessageTemplate
        fields = "__all__"
        widgets = {
            "name": forms.TextInput(attrs={"class": "wide-input"}),
            "subject": forms.TextInput(attrs={"class": "wide-input"}),
            "body": ToastUiWidget(),
            "sms_body": forms.Textarea(attrs={"rows": 3, "cols": 120}),
        }

    class Media:
        css = {"all": ("/static/shared/vendor/toastui/toastui-editor.min.css",)}
        js = ("/static/shared/vendor/toastui/toastui-editor-all.min.js",)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        help_texts = {
            "subject": SUBJECT_HELP_TEXT,
            "sms_body": SMS_BODY_HELP_TEXT,
        }

        for name, help_text in help_texts.items():
            if name in self.fields:
                self.fields[name].help_text = help_text
