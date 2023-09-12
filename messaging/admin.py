from django.contrib import admin, messages
from django.shortcuts import redirect
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from .filters import IsSentListFilter, MessageUserFilter
from .forms import MessageForm
from .models import Message


@admin.register(Message)
class MessageAdmin(SimpleHistoryAdmin):
    change_form_template = "admin/message_change_form.html"
    form = MessageForm

    actions = None
    preserve_filters = True

    list_display = (
        "subject",
        "user_info",
        "created_at",
        "sent_at",
    )

    list_display_links = ("subject",)

    list_filter = (
        ("created_at", DateRangeFilter),
        IsSentListFilter,
        MessageUserFilter,
    )

    search_fields = ("subject", "body")

    def get_fieldsets(self, request, obj=None):
        if self.has_change_permission(request, obj):
            fieldsets = [
                (None, {"fields": ("subject", "body")}),
            ]
        else:
            fieldsets = [
                (None, {"fields": ("subject", "body_preview")}),
            ]

        fieldsets += [
            (
                "výběr příjemců",
                {
                    "description": (
                        "Pro týmy se pošle všem aktivním osobám v týmu (včetně "
                        "asistentů, dodavatelů, spolupracovníků... pokud je tým "
                        "má), kteří nemají pozastavené členství v týmu (týká se "
                        "CF, KF, MF)."
                    ),
                    "fields": ("teams", "groups"),
                },
            ),
            (
                "způsob doručení",
                {"fields": ("by_email", "by_zulip", "by_team_zulip")},
            ),
        ]

        if obj:
            fieldsets += [
                (
                    "příjemci",
                    {
                        "description": (
                            "Aktualizují se po uložení zprávy. Jedné osobě se "
                            "zpráva pošle jen jednou i když je ve více vybraných "
                            "týmech či skupinách."
                        ),
                        "fields": ("recipients_info", "recipient_teams_info"),
                    },
                ),
                (
                    "info",
                    {"fields": ("user_info", "created_at", "sent_at")},
                ),
            ]

        return fieldsets

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # only set user during the first save
            obj.user = request.user
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        fields = [
            "recipients_info",
            "recipient_teams_info",
            "body_preview",
            "user_info",
            "created_at",
            "sent_at",
        ]
        if not self.has_change_permission(request, obj):
            fields += [
                "subject",
                "body",
                "by_email",
                "by_zulip",
                "by_team_zulip",
                "teams",
                "groups",
            ]
        return fields

    def has_change_permission(self, request, obj=None):
        if not obj:
            return True
        if obj.is_sent:
            return False
        return request.user == obj.user

    def has_delete_permission(self, request, obj=None):
        if not obj:
            return False
        if obj.is_sent:
            return False
        return request.user == obj.user

    def get_changeform_initial_data(self, request):
        copy_id = request.GET.get("copy_id")
        if copy_id:
            original = Message.objects.get(id=copy_id)
            return {"body": original.body}
        return None

    def response_post_save_add(self, request, obj):
        if "_save_and_send" in request.POST:
            if obj.has_any_recipient():
                return redirect("admin:messaging_message_send", pk=obj.id)
            messages.warning(
                request,
                "Pro vybrané příjemce a způsoby doručení nevychází žádní výslední příjemci.",
            )
            return redirect("admin:messaging_message_change", object_id=obj.id)
        return super().response_post_save_add(request, obj)

    def response_post_save_change(self, request, obj):
        if "_save_and_send" in request.POST:
            if obj.has_any_recipient():
                return redirect("admin:messaging_message_send", pk=obj.id)
            messages.warning(
                request,
                "Pro vybrané příjemce a způsoby doručení nevychází žádní výslední příjemci.",
            )
            return redirect("admin:messaging_message_change", object_id=obj.id)
        return super().response_post_save_change(request, obj)
