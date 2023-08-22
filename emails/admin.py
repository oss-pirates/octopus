from django.contrib import admin
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import RadioBooleanListFilter
from people.filters import PersonAutocompleteFilter

from .filters import ActiveAccountFilter
from .forms import EmailAccountForm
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
    form = EmailAccountForm
    actions = None
    preserve_filters = True

    list_display = (
        "email",
        "type",
        "alias_targets",
        "has_smtp",
        "is_active",
        "is_auto",
        "is_empty",
        "target",
    )

    list_filter = (
        "type",
        ActiveAccountFilter,
        ("is_auto", RadioBooleanListFilter),
        PersonAutocompleteFilter,
    )

    readonly_fields = (
        "reset_password_link",
        "create_password_info",
        "created_at",
        "changed_at",
        "alias_targets",
        "target",
        "maildir",
    )

    def get_fields(self, request, obj=None):
        # if obj:
        #     return ["email", "reset_password_link"]
        # return ["email", "create_password_info"]
        fields = ["email", "type"]
        if obj:
            fields += ["target"]
        else:
            # TODO accounts for groups
            fields += ["person"]
            # fields += ["person", "group"]
        fields += ["has_smtp", "is_empty"]
        if obj:
            fields += ["is_active", "is_auto", "created_at", "changed_at"]
        fields += ["note"]
        if obj and obj.type == EmailAccount.Type.ALIAS:
            fields += ["alias_targets"]
        if obj and obj.type == EmailAccount.Type.MAILBOX:
            fields += ["maildir"]
        if obj:
            fields += ["history_change_reason"]
        return fields

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj and obj.type == EmailAccount.Type.MAILBOX:
            fields += ["has_smtp"]
        return fields

    @admin.display(description="pro osobu či skupinu")
    def target(self, obj):
        if obj.person:
            return obj.person.change_link()
        if obj.group:
            return obj.group.change_link()
        return "-"

    @admin.display(description="SMTP heslo")
    def create_password_info(self, obj):
        return "Bude vygenerováno nefunkční heslo. Funkční lze vygenerovat po uložení."

    @admin.display(description="SMTP heslo")
    def reset_password_link(self, obj):
        return format_html(
            '<a href="{}">vygenerovat nové heslo</a>',
            reverse("admin:reset_email_account_password", args=(obj.id,)),
        )
