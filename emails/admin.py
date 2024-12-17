from django.contrib import admin, messages
from django.urls import reverse
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin
from unidecode import unidecode

from octopus.utils import RadioBooleanListFilter
from organization.filters import GroupAutocompleteFilter
from people.filters import PersonAutocompleteFilter
from people.search import related_person_search
from shared.search import search
from users.config import GROUP_NAME_ADMIN_TO

from .filters import ActiveAccountFilter, ForWhoListFilter, InternalAccountFilter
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
        "target",
        "alias_targets_short",
        "has_smtp",
        "is_active",
        "is_auto",
    )

    list_filter = (
        "type",
        ("domain", admin.RelatedFieldListFilter),
        ForWhoListFilter,
        ActiveAccountFilter,
        ("is_auto", RadioBooleanListFilter),
        ("has_smtp", RadioBooleanListFilter),
        PersonAutocompleteFilter,
        GroupAutocompleteFilter,
        InternalAccountFilter,
    )

    readonly_fields = (
        "reset_password_link",
        "created_at",
        "changed_at",
        "target",
        "maildir",
        "alias_targets_short",
    )

    search_fields = ("alias_targets",)

    def get_search_results(self, request, queryset, search_term):
        search_term = unidecode(search_term)
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= search(
            queryset.all(), search_term, ["email", "group__name", "group__shortcut"]
        )
        qs |= related_person_search(queryset.all(), search_term)
        return qs, True

    def get_fieldsets(self, request, obj=None):
        if not obj:
            fieldsets = [
                (None, {"fields": ("email", "type")}),
                (
                    "pro koho",
                    {"fields": ("person", "group", "is_system", "account")},
                ),
                (
                    "nastavení",
                    {"fields": ("is_active", "has_smtp")},
                ),
                (
                    "jiné",
                    {"fields": ("note", "is_restricted")},
                ),
            ]

        else:
            fieldsets = [
                (None, {"fields": ("email", "type", "target")}),
                (
                    "změnit pro koho",
                    {
                        "fields": ("person", "group", "is_system", "account"),
                        "classes": ("collapse",),
                    },
                ),
                (
                    "nastavení",
                    {"fields": ("is_active", "has_smtp")},
                ),
            ]

            if obj.type == EmailAccount.Type.ALIAS:
                if not obj.is_system and len(obj.alias_targets) > 50:
                    fieldsets += [
                        (
                            "detaily aliasu",
                            {"fields": ("alias_targets",), "classes": ("collapse",)},
                        )
                    ]
                else:
                    fieldsets += [("detaily aliasu", {"fields": ("alias_targets",)})]

                if obj.has_smtp:
                    fieldsets += [
                        (
                            "nastavení SMTP",
                            {"fields": ("reset_password_link", "allowed_send_as")},
                        )
                    ]

            if obj.type == EmailAccount.Type.MAILBOX:
                fieldsets += [
                    (
                        "detaily schránky",
                        {
                            "fields": (
                                "quota_gb",
                                "maildir",
                                "reset_password_link",
                            )
                        },
                    ),
                    (
                        "nastavení SMTP",
                        {"fields": ("allowed_send_as",)},
                    ),
                ]

            if obj.type == EmailAccount.Type.SENDER:
                fieldsets += [
                    (
                        "nastavení SMTP",
                        {"fields": ("reset_password_link", "allowed_send_as")},
                    )
                ]

            fieldsets += [
                (
                    "jiné",
                    {
                        "fields": (
                            "created_at",
                            "changed_at",
                            "note",
                            "is_restricted",
                            "history_change_reason",
                        )
                    },
                )
            ]

        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj:
            if obj.type == EmailAccount.Type.MAILBOX:
                fields += ["has_smtp"]

            if obj.type == EmailAccount.Type.SENDER:
                fields += ["has_smtp"]

            if obj.type == EmailAccount.Type.ALIAS and not obj.is_system:
                fields += ["alias_targets"]

        return fields

    def has_change_permission(self, request, obj=None):
        can_change = super().has_change_permission(request, obj)
        if (
            obj
            and obj.is_restricted
            and request.user.get_active_group().name != GROUP_NAME_ADMIN_TO
        ):
            return False
        return can_change

    def change_view(self, request, object_id, form_url="", extra_context=None):
        response = super().change_view(
            request,
            object_id,
            form_url,
            extra_context=extra_context,
        )

        account = EmailAccount.objects.get(id=object_id)
        if (
            account.type == EmailAccount.Type.ALIAS
            and account.is_system
            and not account.alias_targets
        ):
            messages.warning(request, "Chybí cíle pro alias!")

        return response

    def save_model(self, request, obj, form, change):
        quota_gb = form.cleaned_data.get("quota_gb")
        if quota_gb:
            obj.quota = quota_gb * 1024 * 1024 * 1024
        super().save_model(request, obj, form, change)

    @admin.display(description="pro koho")
    def target(self, obj):
        if obj.person:
            return obj.person.change_link()
        if obj.group:
            return obj.group.change_link()
        if obj.is_system:
            return "manuální účet"
        if obj.account:
            return obj.account.change_link()
        return "-"

    @admin.display(description="heslo")
    def reset_password_link(self, obj):
        return format_html(
            '<a href="{}">vygenerovat nové heslo</a>',
            reverse("admin:reset_email_account_password", args=(obj.id,)),
        )

    @admin.display(description="cíle pro alias")
    def alias_targets_short(self, obj):
        if obj.alias_targets:
            if len(obj.alias_targets) > 5:
                return f"({len(obj.alias_targets)} emailů)"
            return ", ".join(obj.alias_targets)
        return "-"
