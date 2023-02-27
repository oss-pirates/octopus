from django import forms

from octopus.utils import OctopusAdminMarkdownxWidget

from .models import EmailTemplate


class EmailTemplateForm(forms.ModelForm):
    class Meta:
        model = EmailTemplate
        fields = "__all__"
        widgets = {
            "body": OctopusAdminMarkdownxWidget(attrs={"rows": 30, "cols": 40}),
        }
