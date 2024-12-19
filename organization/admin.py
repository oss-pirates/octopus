from datetime import date
from urllib.parse import urlencode

from django.contrib import admin, messages
from django.contrib.postgres.lookups import Unaccent
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import (
    Color,
    DropdownListFilter,
    GroupExtrasMixin,
    PersonExtrasMixin,
    RadioBooleanListFilter,
    ReadonlyAltFieldsMixin,
    TeamExtrasMixin,
    bool_icon,
    bool_icon_alt,
    get_verbose_name,
)
from people.filters import PersonAutocompleteFilter
from people.search import related_person_search
from shared.search import search
from users.config import ModelPermissionsMixin
from users.utils import is_team_admin, is_this_team_admin

from .filters import (
    ActiveMembershipFilter,
    GroupAutocompleteFilter,
    GroupConfigAutocompleteFilter,
    IsTerminatedFilter,
    ParentTeamAutocompleteFilter,
    RelatedTeamDistrictListFilter,
    RelatedTeamRegionListFilter,
    TeamAutocompleteFilter,
    TeamDistrictListFilter,
    TeamRegionListFilter,
    UserAdminedRelatedTeamsFilter,
    UserAdminedTeamsFilter,
)
from .forms import (
    GroupConfigForm,
    HistoryGroupForm,
    HistoryTeamForm,
    TeamMembershipForm,
)
from .inlines import (
    ChildTeamsInline,
    GroupMembershipReadInline,
    TeamMembershipReadInline,
)
from .models import (
    Group,
    GroupConfig,
    GroupMembership,
    GroupMembershipLog,
    Team,
    TeamMembership,
)
from .utils import (
    create_default_district_teams,
    team_members_count,
    team_suspended_count,
)


@admin.register(Team)
class TeamAdmin(SimpleHistoryAdmin, ReadonlyAltFieldsMixin):
    change_form_template = "admin/team_change_form.html"
    form = HistoryTeamForm

    actions = None
    preserve_filters = True

    list_display = (
        "name",
        "shortcut",
        "type",
        "members_count",
        "is_terminated_alt",
    )

    list_display_links = ("name",)

    fieldsets = [
        (
            None,
            {
                "fields": (
                    "name",
                    "shortcut_part",
                    "shortcut",
                ),
            },
        ),
        (
            "organizační informace",
            {
                "fields": (
                    "parent",
                    "type",
                    "level",
                )
            },
        ),
        (
            "evidenční údaje",
            {
                "fields": (
                    "jurisdiction",
                    "established",
                    "documents_json",
                    "is_terminated",
                    "terminated",
                )
            },
        ),
        (
            "kontakty",
            {
                "fields": (
                    "web_url",
                    "forum_url",
                    "zulip_id",
                    "zulip_internal_url",
                    "contact_email",
                    "calendar_url",
                    "calendar_ical_url",
                    "nextcloud_url",
                )
            },
        ),
        (
            "jiné",
            {
                "fields": (
                    "note",
                    "mailtrain_list_id",
                    "nalodeni_newsletter_id",
                )
            },
        ),
    ]

    autocomplete_fields = ("parent",)

    ordering = [Unaccent("name")]

    search_fields = ("name", "shortcut")

    readonly_fields_alts = (
        ("documents_json", "documents_json_alt"),
        ("is_terminated", "is_terminated_alt"),
        ("parent", "parent_link"),
        ("zulip_id", "zulip_id_link"),
        ("forum_url", "forum_link"),
        ("web_url", "web_link"),
    )

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(members_count=team_members_count()).annotate(
            suspended_count=team_suspended_count()
        )

    def get_inlines(self, request, obj=None):
        inlines = []
        if obj:
            inlines.append(ChildTeamsInline)
            if obj.available_roles and not obj.type_config.hide_members:
                inlines.append(TeamMembershipReadInline)
        return inlines

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        restricted_fields = set()

        if not obj:
            restricted_fields |= {"level", "shortcut"}

        if obj and obj.type == Team.Type.PARTY:
            restricted_fields |= {"parent_link"}

        if not obj or not obj.available_roles:
            restricted_fields |= {"members_count"}

        if not obj or obj.type not in [Team.Type.KS, Team.Type.MS]:
            restricted_fields |= {"mailtrain_list_id", "nalodeni_newsletter_id"}

        gconfig = request.user.get_active_group_config()
        fieldsets = self.replace_readonly_alts_in_fieldsets(request, fieldsets, obj)
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        fields = gconfig.get_readonly_fields(self.model)

        if obj:
            fields |= {"type", "parent"}

            if obj.type_config.shortcut_part:
                fields |= {"shortcut_part"}

            if obj.type_config.restricted_edit:
                if is_team_admin(request.user):
                    fields |= {
                        "documents_json",
                        "established",
                        "is_terminated",
                        "jurisdiction",
                        "name",
                        "parent",
                        "shortcut_part",
                        "terminated",
                        "type",
                    }

        if not self.has_change_permission(request, obj):
            fields |= {"zulip_id", "web_url", "forum_url"}

        return fields

    def get_list_filter(self, request):
        filters = [
            IsTerminatedFilter,
            "level",
            ("type", DropdownListFilter),
            ParentTeamAutocompleteFilter,
            TeamRegionListFilter,
            TeamDistrictListFilter,
        ]

        if is_team_admin(request.user):
            return [UserAdminedTeamsFilter] + filters

        return filters

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change and obj.type == Team.Type.MS:
            create_default_district_teams(obj)
            messages.success(
                request, f"Pod {obj.name} byly vytvořeny podřazené týmy MF, PMS a RegP."
            )

    def has_change_permission(self, request, obj=None):
        perm = super().has_change_permission(request, obj)

        if obj and is_team_admin(request.user):
            return is_this_team_admin(request.user, obj)

        return perm

    @admin.display(description="osob v týmu", ordering="members_count")
    def members_count(self, obj):
        if obj.available_roles:
            if obj.suspended_count > 0:
                return f"{obj.members_count} (+{obj.suspended_count} poz.)"
            return obj.members_count
        return "-"

    @admin.display(description="zakládací listiny apod.")
    def documents_json_alt(self, obj):
        if obj and obj.documents_json:
            links = [
                format_html('<a href="{}" target="_blank">{}</a>', i["url"], i["name"])
                for i in obj.documents_json
            ]
            return mark_safe("<p>" + "<br>".join(links) + "</p>")
        return "-"


@admin.register(TeamMembership)
class TeamMembershipAdmin(admin.ModelAdmin, PersonExtrasMixin, TeamExtrasMixin):
    change_list_template = "admin/team_membership_change_list.html"
    form = TeamMembershipForm

    actions = None
    preserve_filters = True

    list_display = (
        "detail_link",
        "team_link",
        "team_search_icon",
        "person_link",
        "person_search_icon",
        "get_role_display",
        "is_active",
        "started_at",
        "ended_at",
        "expected_end_at",
        "is_suspended_alt",
    )

    list_select_related = ("team", "person")

    search_fields = ("team__name", "team__shortcut")

    ordering = ["-changed_at"]

    fields = (
        "team",
        "person",
        "role",
        "is_active",
        "started_at",
        "ended_at",
        "expected_end_at",
        "started_url",
        "note",
        "is_suspended_alt",
        "created_at",
        "changed_at",
    )

    readonly_fields = ("is_suspended_alt", "created_at", "changed_at", "is_active")

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        qs |= related_person_search(queryset.all(), search_term)
        return qs, True

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        return super().get_queryset(request)

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        if obj:
            if not obj.team.type_config.suspendable:
                fields.remove("is_suspended_alt")
            if obj.team.type_config.auto_members:
                fields.remove("note")
                fields.remove("started_url")
                fields.remove("expected_end_at")
            fields[fields.index("team")] = "team_link"
            fields[fields.index("person")] = "person_link"
            fields[fields.index("role")] = "get_role_display"
        else:
            fields.remove("is_active")
            fields.remove("is_suspended_alt")
            fields.remove("created_at")
            fields.remove("changed_at")
        return fields

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj:
            fields += ["team_link", "person_link", "get_role_display"]
            if obj.team.type_config.auto_members:
                fields += ["started_at", "ended_at"]
        return fields

    def get_list_filter(self, request):
        filters = [
            TeamAutocompleteFilter,
            PersonAutocompleteFilter,
            ActiveMembershipFilter,
            "team__level",
            ("team__type", DropdownListFilter),
            ("role", DropdownListFilter),
            RelatedTeamRegionListFilter,
            RelatedTeamDistrictListFilter,
        ]

        if is_team_admin(request.user):
            return [UserAdminedRelatedTeamsFilter] + filters

        return filters

    def get_changeform_initial_data(self, request):
        initial = super().get_changeform_initial_data(request)
        if "started_at" not in initial:
            initial["started_at"] = date.today()
        return initial

    def has_change_permission(self, request, obj=None):
        perm = super().has_change_permission(request, obj)

        if obj and is_team_admin(request.user):
            if obj.team.type_config.restricted_edit:
                return False
            return is_this_team_admin(request.user, obj.team)

        return perm

    def has_delete_permission(self, request, obj=None):
        if obj and obj.team.type_config.auto_members:
            return False

        if obj and is_team_admin(request.user):
            if obj.team.type_config.restricted_edit:
                return False
            return is_this_team_admin(request.user, obj.team)

        return super().has_delete_permission(request, obj)

    def _another_redirect(self, obj):
        url = reverse("admin:organization_teammembership_add")
        params = {
            "team": obj.team_id,
            "started_at": obj.started_at or "",
            "ended_at": obj.ended_at or "",
            "expected_end_at": obj.expected_end_at or "",
            "started_url": obj.started_url or "",
            "note": obj.note or "",
        }
        if obj.role == TeamMembership.Role.MEMBER:
            params["role"] = obj.role
        return redirect(f"{url}?{urlencode(params)}")

    def response_add(self, request, obj, post_url_continue=None):
        response = super().response_add(request, obj, post_url_continue)
        if "_addanother" in request.POST:
            return self._another_redirect(obj)
        return response

    def response_change(self, request, obj):
        response = super().response_change(request, obj)
        if "_addanother" in request.POST:
            return self._another_redirect(obj)
        return response

    @admin.display(description="detail")
    def detail_link(self, obj):
        return "detail"


@admin.register(Group)
class GroupAdmin(SimpleHistoryAdmin, TeamExtrasMixin):
    MAX_INLINE_MEMBERS = 200

    change_form_template = "admin/group_change_form.html"
    preserve_filters = True
    form = HistoryGroupForm

    list_display = (
        "name",
        "members_count",
        "shortcut",
        "rejman_code",
        "team_link",
        "team_search_icon",
        "management",
        "voting",
        "forum_link",
        "sync_status",
    )

    list_select_related = ("team",)

    search_fields = ("name", "team__name", "shortcut")

    fieldsets = [
        (
            None,
            {
                "fields": (
                    "name",
                    "shortcut",
                    "members_count",
                    "voting",
                    "team_link",
                    "note",
                )
            },
        ),
        (
            "konfigurace",
            {
                "fields": (
                    "management",
                    "config",
                    "config_link",
                )
            },
        ),
        (
            "synchronizace",
            {
                "fields": (
                    "rejman_code",
                    "forum_id",
                    "forum_link",
                    "redmine_id",
                    "redmine_link",
                    "sync_to_forum",
                    "sync_to_keycloak",
                    "sync_to_nextcloud",
                    "sync_to_redmine",
                )
            },
        ),
    ]

    inlines = (GroupMembershipReadInline,)

    actions = ["merge_groups"]

    ordering = [Unaccent("name")]

    @admin.action(permissions=["merge_groups"], description="Sloučit skupiny")
    def merge_groups(self, request, queryset):
        if queryset.count() != 2:
            messages.error(request, "Pro sloučení vyber právě dvě skupiny")
            return

        group = queryset.exclude(management=Group.Management.FORUM).first()
        forum_group = queryset.filter(management=Group.Management.FORUM).first()
        if not group or not forum_group:
            messages.error(
                request, "Jedna ze skupin musí mít správu „fórum“ a druhá nikoliv"
            )
            return

        if group.forum_id:
            messages.error(
                request,
                "Skupina již má nastaveno ID ve fóru a tak do ní nelze sloučit jinou skupinu z fóra",
            )

        group.forum_id = forum_group.forum_id
        if forum_group.sync_to_keycloak:
            group.rejman_code = forum_group.rejman_code or group.rejman_code
        else:
            group.rejman_code = group.rejman_code or forum_group.rejman_code
        group.sync_to_forum = True
        group.sync_to_keycloak = group.sync_to_keycloak or forum_group.sync_to_keycloak
        group.sync_to_nextcloud = (
            group.sync_to_nextcloud or forum_group.sync_to_nextcloud
        )
        group.sync_to_redmine = group.sync_to_redmine or forum_group.sync_to_redmine
        group.voting = group.voting or forum_group.voting

        for acc in forum_group.emailaccount_set.all():
            acc.group = group
            acc._change_reason = "změna skupiny po sloučení skupin"
            acc.save()

        forum_group.delete()
        group.save()
        messages.success(request, "Skupiny byly sloučeny")

    def has_merge_groups_permission(self, request):
        return request.user.has_perm("organization.merge_groups")

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        qs = super().get_queryset(request)
        return qs.annotate(members_count=Count("membership", distinct=True))

    def get_list_filter(self, request):
        list_filter = [
            "management",
            ("voting", RadioBooleanListFilter),
            TeamAutocompleteFilter,
            RelatedTeamRegionListFilter,
            RelatedTeamDistrictListFilter,
            ("sync_to_forum", RadioBooleanListFilter),
            ("sync_to_keycloak", RadioBooleanListFilter),
            ("sync_to_nextcloud", RadioBooleanListFilter),
            ("sync_to_redmine", RadioBooleanListFilter),
        ]
        gconfig = request.user.get_active_group_config()
        if "config_link" in gconfig.get_fields(self.model):
            list_filter.append(GroupConfigAutocompleteFilter)
        return list_filter

    def get_inlines(self, request, obj=None):
        inlines = []
        if obj:
            if obj.members_count <= self.MAX_INLINE_MEMBERS:
                inlines.append(GroupMembershipReadInline)
        return inlines

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        restricted_fields = None
        if obj and obj.management == Group.Management.FORUM:
            restricted_fields = ["sync_to_forum", "forum_id", "team_link"]
        gconfig = request.user.get_active_group_config()
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        fields = gconfig.get_readonly_fields(self.model)
        if obj and obj.config and obj.config.voting:
            fields |= {"voting"}
        return fields

    @admin.display(description="členů skupiny", ordering="members_count")
    def members_count(self, obj):
        url = reverse("admin:organization_groupmembership_changelist")
        return format_html(
            '<a href="{}?group__id__exact={}">{}</a>', url, obj.id, obj.members_count
        )

    @admin.display(description="pro tým")
    def team_link(self, obj):
        return super().team_link(obj)

    @admin.display(
        description=mark_safe(
            '<abbr title="(do Fóra) (do SSO) (do Mraku) (do Redmine)">sync</abbr>'
        )
    )
    def sync_status(self, obj):
        if obj:
            if obj.management == Group.Management.FORUM:
                icons = [bool_icon_alt(False, "do Fóra")]
            else:
                icons = [bool_icon(obj.sync_to_forum, "do Fóra")]
            icons += [
                bool_icon(obj.sync_to_keycloak, "do SSO"),
                bool_icon(obj.sync_to_nextcloud, "do Mraku"),
                bool_icon(obj.sync_to_redmine, "do Redmine"),
            ]
            return mark_safe(" ".join(icons))
        return "-"

    @admin.display(description="konfigurace")
    def config_link(self, obj):
        if obj and obj.config:
            url = reverse(
                "admin:organization_groupconfig_change", args=(obj.config.id,)
            )
            return format_html('<a href="{}">{}</a>', url, obj.config)
        return "-"


@admin.register(GroupMembership)
class GroupMembershipAdmin(admin.ModelAdmin, PersonExtrasMixin, GroupExtrasMixin):
    actions = None
    preserve_filters = True

    list_display = (
        "detail_link",
        "group_link",
        "group_search_icon",
        "person_link",
        "person_search_icon",
        "is_auto",
        "team_membership_link",
    )

    list_select_related = (
        "person",
        "group",
        "team_membership",
        "team_membership__team",
        "team_membership__person",
    )

    list_filter = (
        ("is_auto", RadioBooleanListFilter),
        PersonAutocompleteFilter,
        GroupAutocompleteFilter,
    )

    search_fields = ("group__name", "group__shortcut")

    fields = (
        "person_link",
        "group",
        "is_auto",
        "team_membership",
        "note",
        "created_at",
        "changed_at",
    )

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        qs |= related_person_search(queryset.all(), search_term)
        return qs, True

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        return super().get_queryset(request)

    def has_delete_permission(self, request, obj=None):
        if obj and obj.is_auto:
            return False
        return super().has_delete_permission(request, obj)

    @admin.display(description="detail")
    def detail_link(self, obj):
        return "detail"


@admin.register(GroupMembershipLog)
class GroupMembershipLogAdmin(admin.ModelAdmin, PersonExtrasMixin, GroupExtrasMixin):
    EVENT_COLORS = {
        GroupMembershipLog.ADD: Color.GREEN,
        GroupMembershipLog.REMOVE: Color.ORANGE,
    }

    actions = None
    preserve_filters = True

    list_display = (
        "created_at",
        "colored_event",
        "group_link",
        "group_search_icon",
        "person_link",
        "person_search_icon",
        "is_auto",
    )

    list_select_related = ("person", "group")

    list_filter = (
        "event",
        ("is_auto", RadioBooleanListFilter),
        PersonAutocompleteFilter,
        GroupAutocompleteFilter,
    )

    search_fields = ("group__name", "group__shortcut")

    fields = ("colored_event", "person_link", "group", "is_auto", "created_at")

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        qs |= related_person_search(queryset.all(), search_term)
        return qs, True

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        return super().get_queryset(request)

    @admin.display(description="událost", ordering="event")
    def colored_event(self, obj):
        return format_html(
            '<span style="color: #{};">{}</span>',
            self.EVENT_COLORS[obj.event],
            obj.get_event_display(),
        )


@admin.register(GroupConfig)
class GroupConfigAdmin(ModelPermissionsMixin, admin.ModelAdmin, ReadonlyAltFieldsMixin):
    form = GroupConfigForm
    actions = None
    preserve_filters = True

    list_display = (
        "name",
        "groups_count",
        "team_type_or_team",
        "shortcut_part",
        "name_format",
        "voting",
        "forum_priority",
        "management",
    )

    list_filter = (
        ("management", DropdownListFilter),
        ("team_type", DropdownListFilter),
        ("voting", RadioBooleanListFilter),
    )

    list_select_related = ("team",)

    search_fields = ("name", "shortcut_part", "name_format")

    fieldsets = [
        (
            None,
            {"fields": ("name",)},
        ),
        (
            "typy týmu nebo tým pro který se aplikuje",
            {
                "fields": (
                    "team_type",
                    "team",
                )
            },
        ),
        (
            "nastavení skupiny",
            {
                "fields": (
                    "name_format",
                    "shortcut_part",
                    "voting",
                    "forum_priority",
                )
            },
        ),
        (
            "podmínky členství",
            {
                "description": "Zkratky týmů se vyhodnocují jako regulární výrazy na plnou shodu (jako by začínaly <tt>'^'</tt> a končily <tt>'$'</tt>). Lze tak použít přímo konkrétní zkratku <tt>'RP'</tt>, <tt>'OLK-KF'</tt>, apod. A nebo regulární výraz <tt>'PHA-KET-.+'</tt>, <tt>'.+-PMS'</tt>, apod.",
                "fields": (
                    "is_shallow",
                    "bound_roles_json",
                    "precondition_roles_json",
                ),
            },
        ),
    ]

    ordering = [Unaccent("name")]

    readonly_fields_alts = (
        ("bound_roles_json", "bound_roles_alt"),
        ("precondition_roles_json", "precondition_roles_alt"),
    )

    def get_search_results(self, request, queryset, search_term):
        qs = search(queryset.all(), search_term, self.search_fields)
        return qs, True

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(groups_count=Count("group", distinct=True))

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        return self.replace_readonly_alts_in_fieldsets(request, fieldsets, obj)

    def get_team_for_restrictions(self, obj):
        return None

    @admin.display(description="skupin", ordering="groups_count")
    def groups_count(self, obj):
        url = reverse("admin:organization_group_changelist")
        return format_html(
            '<a href="{}?config__id__exact={}">{}</a>', url, obj.id, obj.groups_count
        )

    def _print_roles(self, roles):
        out = []
        for item in roles:
            out.append(
                f"<tr><td>{item.print_type()}</td><td>{item.print_role()}</td><td>{item.print_shortcut()}</td><td>{item.print_is_suspended()}</td></tr>"
            )
        if out:
            rows = "".join(out)
            return mark_safe(
                f"<table><tr><th>typ týmu</th><th>role</th><th>zkratka</th><th>pozastaveno</th></tr>{rows}</table>"
            )
        return "-"

    @admin.display(description=get_verbose_name(GroupConfig, "bound_roles_json"))
    def bound_roles_alt(self, obj):
        return self._print_roles(obj.bound_roles)

    @admin.display(description=get_verbose_name(GroupConfig, "precondition_roles_json"))
    def precondition_roles_alt(self, obj):
        return self._print_roles(obj.precondition_roles)

    @admin.display(description="typ týmu či tým")
    def team_type_or_team(self, obj):
        if obj.team_type:
            return obj.get_team_type_display()
        return obj.team.change_link()
