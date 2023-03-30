from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import RadioBooleanListFilter

from .models import EmailAccount, EmailDomain


@admin.register(EmailDomain)
class EmailDomainAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("name", "is_active")
    list_filter = (("is_active", RadioBooleanListFilter),)
    fields = ("name", "is_active")


@admin.register(EmailAccount)
class EmailAccountAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True

    list_display = (
        "email",
        "type",
        "alias_targets",
        "has_smtp",
        "is_active",
        "is_auto",
    )
    readonly_fields = ("reset_password_link", "create_password_info")

    def get_fields(self, request, obj=None):
        # if obj:
        #     return ["email", "reset_password_link"]
        # return ["email", "create_password_info"]
        fields = [
            "email",
            "type",
            "has_smtp",
            "is_active",
        ]
        if obj:
            if obj.type == EmailAccount.Type.ALIAS:
                fields += ["alias_targets"]
            fields += ["is_auto", "created_at", "changed_at"]
        fields += ["note"]
        return fields

    @admin.display(description="SMTP heslo")
    def create_password_info(self, obj):
        return "Bude vygenerováno nefunkční heslo. Funkční lze vygenerovat po uložení."

    @admin.display(description="SMTP heslo")
    def reset_password_link(self, obj):
        return format_html(
            '<a href="{}">vygenerovat nové heslo</a>',
            reverse("admin:reset_email_account_password", args=(obj.id,)),
        )
