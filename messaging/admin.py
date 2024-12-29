from django.contrib import admin, messages
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import RadioBooleanListFilter, TeamExtrasMixin, bool_icon_optional
from people.filters import RegionListFilter
from shared.search import search
from users.config import GROUP_NAME_ADMIN_TEAM

from .filters import (
    MessageIsSentListFilter,
    MessagePersonRecipientFilter,
    MessageTemplateUserFilter,
    MessageUserFilter,
    VotingMessageIsSentListFilter,
)
from .forms import MessageForm, MessageTemplateForm, SmsCounterForm, VotingMessageForm
from .models import Message, MessageTemplate, SmsCounter, VotingMessage
from .utils import format_sms_costs


@admin.register(Message)
class MessageAdmin(SimpleHistoryAdmin):
    change_list_template = "admin/message_change_list.html"
    change_form_template = "admin/message_change_form.html"
    form = MessageForm

    actions = None
    preserve_filters = True

    list_display = ("subject", "user_info", "send_info", "is_private_icon")

    list_display_links = ("subject",)

    list_filter = (
        ("created_at", DateRangeFilter),
        MessageIsSentListFilter,
        MessageUserFilter,
        MessagePersonRecipientFilter,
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
        "send_info",
        "is_private_icon",
    )

    search_fields = ("subject", "body", "sms_body")

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_fieldsets(self, request, obj=None):
        if self.has_change_permission(request, obj):
            if request.user.has_perm(
                "messaging.send_sms_info"
            ) or request.user.has_perm("messaging.send_sms_for_cf"):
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

        targets = ("teams", "groups", "people")
        if request.user.get_active_group().name == GROUP_NAME_ADMIN_TEAM:
            if not obj or obj.user == request.user:
                targets = ("teams",)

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
                    "fields": targets,
                },
            ),
            ("způsob doručení", {"fields": channels}),
            (
                "další nastavení",
                {"fields": ("user_as_email_sender", "schedule_send_at")},
            ),
        ]

        if obj:
            if obj.by_sms_info or obj.by_sms_for_cf:
                recipients_fields = (
                    "recipients_info",
                    "sms_info",
                    "recipient_teams_info",
                )
            else:
                recipients_fields = ("recipients_info", "recipient_teams_info")

            info_fields = ["user_info", "created_at"]
            if obj.is_sent or obj.is_scheduled:
                info_fields.append("send_info")

            fieldsets += [
                (
                    "příjemci",
                    {
                        "description": (
                            "Aktualizují se po uložení zprávy. Jedné osobě se "
                            "zpráva pošle jen jednou i když je ve více vybraných "
                            "týmech či skupinách."
                        ),
                        "fields": recipients_fields,
                    },
                ),
                ("info", {"fields": info_fields}),
            ]

        return fieldsets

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
        if obj.is_sent or obj.is_scheduled:
            return False
        return request.user == obj.user

    def has_delete_permission(self, request, obj=None):
        if not obj:
            return False
        if obj.is_sent or obj.is_scheduled:
            return False
        return request.user == obj.user

    def get_changeform_initial_data(self, request):
        template_id = request.GET.get("template_id")
        if template_id:
            template = MessageTemplate.objects.get(id=template_id)
            return {
                "subject": template.subject,
                "body": template.body,
                "sms_body": template.sms_body,
            }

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

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        obj = self.get_object(request, object_id)

        if obj.is_scheduled and not obj.is_sent and request.user == obj.user:
            extra_context["show_cancel"] = True
        else:
            extra_context["show_cancel"] = False

        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )

    @admin.display(description="důvěrná")
    def is_private_icon(self, obj):
        return bool_icon_optional(obj.is_private)


@admin.register(VotingMessage)
class VotingMessageAdmin(SimpleHistoryAdmin):
    form = VotingMessageForm

    actions = None
    preserve_filters = True

    list_display = (
        "subject",
        "election_link_short",
        "user_info",
        "send_info",
        "sms_send_info",
    )

    list_display_links = ("subject",)

    list_filter = (
        ("created_at", DateRangeFilter),
        VotingMessageIsSentListFilter,
        MessageUserFilter,
        RegionListFilter,
    )

    readonly_fields = (
        "recipients_info",
        "body_preview",
        "user_info",
        "sms_info",
        "created_at",
        "sent_at",
        "sms_sent_at",
        "election_link",
        "election_link_short",
        "send_info",
        "sms_send_info",
        "template_info",
    )

    search_fields = ("subject", "body", "sms_body")

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_fieldsets(self, request, obj=None):
        if not obj:
            return [(None, {"fields": ("election_uuid", "template", "template_info")})]

        if self.has_change_permission(request, obj):
            if request.user.has_perm("messaging.send_sms_voting"):
                fields = ("election_link", "subject", "body", "sms_body")
            else:
                fields = ("election_link", "subject", "body")
            fieldsets = [(None, {"fields": fields})]
        else:
            fieldsets = [
                (
                    None,
                    {
                        "fields": (
                            "election_link",
                            "subject",
                            "body_preview",
                            "sms_body",
                        )
                    },
                ),
            ]

        targets = ["target_voters"]
        channels = ["by_email", "by_zulip"]
        if request.user.has_perm("messaging.send_sms_voting") or obj.is_sent:
            targets.append("target_voters_sms")
            channels.append("by_sms_voting")

        if "by_sms_voting" in channels and not obj.is_sent:
            channels.append("sms_counter")

        fieldsets += [
            ("výběr příjemců", {"fields": targets}),
            ("způsob doručení", {"fields": channels}),
            (
                "další nastavení",
                {"fields": ("schedule_send_at", "sms_schedule_send_at")},
            ),
        ]

        if obj.by_sms_voting:
            recipients_fields = ("recipients_info", "sms_info")
        else:
            recipients_fields = ("recipients_info",)

        info_fields = ["user_info", "created_at"]
        if obj.by_email or obj.by_zulip:
            info_fields.append("send_info")
        if obj.by_sms_voting:
            info_fields.append("sms_send_info")

        fieldsets += [
            (
                "příjemci",
                {
                    "description": "Aktualizují se po uložení zprávy.",
                    "fields": recipients_fields,
                },
            ),
            ("info", {"fields": info_fields}),
        ]

        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj:
            return list(fields) + ["election_uuid"]
        return fields

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # only set user during the first save
            obj.user = request.user

            template = form.cleaned_data["template"]
            election = obj.get_election()
            obj.subject = template.render_subject(election)
            obj.body = template.render_body(election, request.user)

            if obj.body:
                obj.by_email = True
                obj.by_zulip = True

            if request.user.has_perm("messaging.send_sms_voting"):
                obj.sms_body = template.render_sms_body(election, request.user)

                if obj.sms_body:
                    obj.by_sms_voting = True

                obj.sms_counter = SmsCounter.get_avaliable_counters(
                    request.user
                ).first()

        super().save_model(request, obj, form, change)

    def has_change_permission(self, request, obj=None):
        if not obj:
            return super().has_change_permission(request, obj)
        if obj.is_sent or obj.is_scheduled:
            return False
        return request.user == obj.user

    def has_delete_permission(self, request, obj=None):
        if not obj:
            return False
        if obj.is_sent or obj.is_scheduled:
            return False
        return request.user == obj.user

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "sms_counter":
            counters = SmsCounter.get_avaliable_counters(request.user)
            kwargs["queryset"] = counters
            kwargs["initial"] = counters.first()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def response_post_save_change(self, request, obj):
        if "_save_and_send" in request.POST:
            if obj.has_any_recipient():
                return redirect("admin:messaging_votingmessage_send", pk=obj.id)
            messages.warning(
                request,
                "Pro vybrané příjemce a způsoby doručení nevychází žádní výslední příjemci.",
            )
            return redirect("admin:messaging_votingmessage_change", object_id=obj.id)
        return super().response_post_save_change(request, obj)

    def change_view(self, request, object_id, form_url="", extra_context=None):
        extra_context = extra_context or {}
        obj = self.get_object(request, object_id)

        if (
            (obj.is_scheduled or obj.is_sms_scheduled)
            and not (obj.is_sent or obj.is_sms_sent)
            and request.user == obj.user
        ):
            extra_context["show_cancel"] = True
        else:
            extra_context["show_cancel"] = False

        return super().change_view(
            request, object_id, form_url, extra_context=extra_context
        )

    @admin.display(description="Nápověda")
    def template_info(self, obj):
        return mark_safe(
            "Hlasovací zprávy ze šablony mohou automaticky vytvořit zkrácené URL adresy na "
            'hlasování pomocí <a href="https://z.pirati.cz/" target="_blank">Pirátského zkracovače</a>. '
            "Jsou unikátní pro každou hlasovací zprávu. Autor zprávy je nalezne po "
            "přihlášení do Pirátského zkracovače, kde může vidět i počty kliknutí."
        )


@admin.register(SmsCounter)
class SmsCounterAdmin(admin.ModelAdmin, TeamExtrasMixin):
    form = SmsCounterForm

    actions = None
    preserve_filters = True

    list_display = ("name", "team_link", "costs_total", "costs_2025", "costs_2024")

    list_select_related = ("team",)

    readonly_fields = ("team_link", "costs_total", "costs_2025", "costs_2024")

    def get_fields(self, request, obj=None):
        if obj:
            return (
                "name",
                "team_link",
                "note",
                "costs_total",
                "costs_2025",
                "costs_2024",
            )
        return ("name", "team", "note")

    @admin.display(description="celkové náklady")
    def costs_total(self, obj):
        costs = sum(obj.message_set.values_list("sms_costs", flat=True)) + sum(
            obj.votingmessage_set.values_list("sms_costs", flat=True)
        )
        return f"{format_sms_costs(costs)} Kč"

    @admin.display(description="náklady 2024")
    def costs_2024(self, obj):
        costs = sum(
            obj.message_set.filter(sent_at__year=2024).values_list(
                "sms_costs", flat=True
            )
        ) + sum(
            obj.votingmessage_set.filter(sent_at__year=2024).values_list(
                "sms_costs", flat=True
            )
        )
        return f"{format_sms_costs(costs)} Kč"

    @admin.display(description="náklady 2025")
    def costs_2025(self, obj):
        costs = sum(
            obj.message_set.filter(sent_at__year=2025).values_list(
                "sms_costs", flat=True
            )
        ) + sum(
            obj.votingmessage_set.filter(sent_at__year=2025).values_list(
                "sms_costs", flat=True
            )
        )
        return f"{format_sms_costs(costs)} Kč"


@admin.register(MessageTemplate)
class MessageTemplateAdmin(SimpleHistoryAdmin):
    change_form_template = "admin/message_template_change_form.html"
    form = MessageTemplateForm

    actions = None
    preserve_filters = True

    list_display_links = ("name",)

    search_fields = ("name", "subject", "body", "sms_body")

    def get_list_display(self, request):
        if request.user.has_perm("messaging.edit_voting_message_templates"):
            return ("name", "use_link", "is_public", "is_shared", "user_info", "type")
        return ("name", "use_link", "is_public", "is_shared", "user_info")

    def get_list_filter(self, request):
        if request.user.has_perm("messaging.edit_voting_message_templates"):
            return (
                "type",
                ("is_public", RadioBooleanListFilter),
                ("is_shared", RadioBooleanListFilter),
                MessageTemplateUserFilter,
            )
        return (
            ("is_public", RadioBooleanListFilter),
            ("is_shared", RadioBooleanListFilter),
            MessageTemplateUserFilter,
        )

    def get_fieldsets(self, request, obj=None):
        if request.user.has_perm("messaging.edit_voting_message_templates"):
            fields = ["type", "name", "is_public", "is_shared"]
        else:
            fields = ["name", "is_public", "is_shared"]

        if obj and obj.type == MessageTemplate.Type.VOTING:
            fields.remove("is_public")
            fields.remove("is_shared")

        fieldsets = [
            (None, {"fields": fields}),
            ("šablony", {"fields": ("subject", "body", "sms_body")}),
        ]

        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        fields = ["user_info", "use_link"]
        if obj and obj.type == MessageTemplate.Type.VOTING:
            fields.append("type")
        if obj and obj.user != request.user:
            fields.append("is_public")
            fields.append("is_shared")
        return fields

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.filter(Q(is_public=True) | Q(is_public=False, user=request.user))
        if not request.user.has_perm("messaging.edit_voting_message_templates"):
            qs = qs.exclude(type=MessageTemplate.Type.VOTING)
        return qs

    def save_model(self, request, obj, form, change):
        if not obj.pk:
            # only set user during the first save
            obj.user = request.user
        super().save_model(request, obj, form, change)

    def has_view_permission(self, request, obj=None):
        can_view = super().has_view_permission(request, obj)
        if can_view and obj:
            if obj.is_public:
                return True
            if obj.user != request.user:
                return False
        return can_view

    def has_change_permission(self, request, obj=None):
        if not obj:
            return super().has_change_permission(request, obj)
        if obj.is_shared:
            return True
        if obj.type == MessageTemplate.Type.VOTING and request.user.has_perm(
            "messaging.edit_voting_message_templates"
        ):
            return True
        return request.user == obj.user

    def has_delete_permission(self, request, obj=None):
        if not obj:
            return False
        if request.user == obj.user:
            return True
        if obj.type == MessageTemplate.Type.VOTING and request.user.has_perm(
            "messaging.edit_voting_message_templates"
        ):
            return True
        return False

    @admin.display(description="použít")
    def use_link(self, obj):
        if obj.type == MessageTemplate.Type.COMMON:
            return format_html(
                '<a href="{}?template_id={}">použít</a>',
                reverse("admin:messaging_message_add"),
                obj.id,
            )
        return "-"
