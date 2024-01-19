from django.contrib import admin, messages
from django.db.models import Q, Sum
from django.shortcuts import redirect
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import RadioBooleanListFilter, TeamExtrasMixin, bool_icon_optional
from people.filters import RegionListFilter
from shared.search import search

from .filters import IsSentListFilter, MessageUserFilter
from .forms import MessageForm, SmsCounterForm
from .models import Message, SmsCounter
from .utils import format_sms_costs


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
        "is_private_icon",
    )

    list_display_links = ("subject",)

    list_filter = (
        ("created_at", DateRangeFilter),
        IsSentListFilter,
        MessageUserFilter,
        ("is_private", RadioBooleanListFilter),
        RegionListFilter,
    )

    readonly_fields = (
        "recipients_info",
        "recipient_teams_info",
        "body_preview",
        "user_info",
        "sms_info",
        "created_at",
        "sent_at",
        "is_private_icon",
    )

    search_fields = ("subject", "body")

    def get_fieldsets(self, request, obj=None):
        if self.has_change_permission(request, obj):
            if Message.can_send_sms(request.user):
                fields = ("subject", "body", "sms_body", "is_private")
            else:
                fields = ("subject", "body", "is_private")
            fieldsets = [(None, {"fields": fields})]
        else:
            fieldsets = [
                (
                    None,
                    {
                        "fields": (
                            "subject",
                            "body_preview",
                            "sms_body",
                            "is_private_icon",
                        )
                    },
                ),
            ]

        channels = ["by_email", "by_zulip", "by_team_zulip"]
        if request.user.has_perm("messaging.send_sms_info") or (obj and obj.is_sent):
            channels.append("by_sms_info")
        if request.user.has_perm("messaging.send_sms_for_cf") or (obj and obj.is_sent):
            channels.append("by_sms_for_cf")

        if ("by_sms_info" in channels or "by_sms_for_cf" in channels) and (
            not obj or obj and not obj.is_sent
        ):
            channels.append("sms_counter")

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
                    "fields": ("teams", "groups", "people"),
                },
            ),
            (
                "způsob doručení",
                {"fields": channels},
            ),
            (
                "další nastavení",
                {"fields": ("user_as_email_sender",)},
            ),
        ]

        if obj:
            if obj.by_sms_info or obj.by_sms_for_cf:
                info_fields = ("recipients_info", "sms_info", "recipient_teams_info")
            else:
                info_fields = ("recipients_info", "recipient_teams_info")
            fieldsets += [
                (
                    "příjemci",
                    {
                        "description": (
                            "Aktualizují se po uložení zprávy. Jedné osobě se "
                            "zpráva pošle jen jednou i když je ve více vybraných "
                            "týmech či skupinách."
                        ),
                        "fields": info_fields,
                    },
                ),
                (
                    "info",
                    {"fields": ("user_info", "created_at", "sent_at")},
                ),
            ]

        return fieldsets

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.has_perm("messaging.view_all_messages"):
            return qs
        return qs.filter(Q(is_private=False) | Q(is_private=True, user=request.user))

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # only set user during the first save
            obj.user = request.user
        super().save_model(request, obj, form, change)

    def has_view_permission(self, request, obj=None):
        can_view = super().has_view_permission(request, obj)
        if can_view and obj:
            if request.user.has_perm("messaging.view_all_messages"):
                return True
            if obj.is_private and obj.user != request.user:
                return False
        return can_view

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

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "sms_counter":
            counters = SmsCounter.get_avaliable_counters(request.user)
            kwargs["queryset"] = counters
            kwargs["initial"] = counters.first()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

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

    @admin.display(description="důvěrná")
    def is_private_icon(self, obj):
        return bool_icon_optional(obj.is_private)


@admin.register(SmsCounter)
class SmsCounterAdmin(admin.ModelAdmin, TeamExtrasMixin):
    form = SmsCounterForm

    actions = None
    preserve_filters = True

    list_display = ("name", "team_link", "costs_total", "costs_2024")

    list_select_related = ("team",)

    readonly_fields = ("team_link", "costs_total", "costs_2024")

    def get_fields(self, request, obj=None):
        if obj:
            return ("name", "team_link", "note", "costs_total", "costs_2024")
        return ("name", "team", "note")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            costs_total=Sum("message__sms_costs", default=0),
            costs_2024=Sum(
                "message__sms_costs", filter=Q(message__sent_at__year=2024), default=0
            ),
        )

    @admin.display(description="celkové náklady")
    def costs_total(self, obj):
        return f"{format_sms_costs(obj.costs_total)} Kč"

    @admin.display(description="náklady 2024")
    def costs_2024(self, obj):
        return f"{format_sms_costs(obj.costs_2024)} Kč"
