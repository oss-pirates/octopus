from datetime import date, timedelta

from django.contrib import admin
from django.db.models import Count, Q
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import PersonExtrasMixin
from people.filters import PersonDistrictListFilter, PersonRegionListFilter
from people.search import related_person_search

from .filters import IsReadyListFilter, TeamDistrictListFilter, TeamRegionListFilter
from .models import (
    MembershipApplication,
    PaperApplication,
    SupporterApplication,
    VerificationApplication,
)


class ExtraFieldsMixin:
    @admin.display(description="detail")
    def detail_link(self, obj):
        return "detail"

    @admin.display(description="ověřena", boolean=True)
    def is_verified(self, obj):
        return obj.person.is_verified

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name(self, obj):
        return obj.team.full_name()

    @admin.display(description="ID ve fóru")
    def forum_link(self, obj):
        return obj.person.forum_link()


@admin.register(VerificationApplication)
class VerificationApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    show_whole_region = True
    actions = None
    preserve_filters = True

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "is_ready_icon",
        "team_name",
        "created_by",
        "approved_by",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__parent", "created_by", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        IsReadyListFilter,
        TeamRegionListFilter,
        TeamDistrictListFilter,
    )

    fields = (
        "colored_status",
        "created_by",
        "created_at",
        "person_link",
        "forum_link",
        "is_ready_help",
        "team_name",
        "approved_by",
        "changed_at",
    )

    readonly_fields = fields

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        # poznačíme si request kvůli generování process_link
        self.request = request

        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()
        if config.limit_by_region:
            qs = qs.filter(person__region__in=config.get_user_regions(request.user))
        if config.limit_by_district:
            # pro limit_by_district omezujeme dle regionu, protože PMS může
            # ověřovat totožnost pro celý kraj
            regions = [t.parent for t in config.get_user_districts(request.user)]
            qs = qs.filter(person__region__in=regions)

        # hromadně anotujeme pro efektivnější is_ready
        qs = qs.annotate(
            new_membership_applications_count=Count(
                "person__membershipapplication",
                distinct=True,
                filter=Q(
                    person__membershipapplication__status=MembershipApplication.NEW
                ),
            ),
            new_supporter_applications_count=Count(
                "person__supporterapplication",
                distinct=True,
                filter=Q(person__supporterapplication__status=SupporterApplication.NEW),
            ),
        )

        return qs

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        if request.user.has_perm("applications.process_verification"):
            return list(list_display) + ["process_link"]
        return list_display

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        if request.user.has_perm("applications.process_verification"):
            return list(fields) + ["process_link"]
        return fields

    @admin.display(description="akce")
    def process_link(self, obj):
        if obj.status == VerificationApplication.NEW:
            if obj.person == self.request.user.person:
                return format_html('<abbr title="nemůžete ověřit sebe">nelze</abbr>')
            return format_html(
                '<a href="{}">ověřit</a>',
                reverse("admin:verification_process", args=(obj.id,)),
            )
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    def is_ready(self, obj):
        if obj.status != VerificationApplication.NEW:
            return False
        if hasattr(obj, "new_supporter_applications_count"):
            if obj.new_supporter_applications_count:
                return False
            if obj.new_membership_applications_count:
                return False
        else:
            if SupporterApplication.objects.filter(
                person=obj.person, status=SupporterApplication.NEW
            ).exists():
                return False
            if MembershipApplication.objects.filter(
                person=obj.person, status=MembershipApplication.NEW
            ).exists():
                return False
        return True

    @admin.display(description="ihned")
    def is_ready_icon(self, obj):
        if self.is_ready(obj):
            return mark_safe('<img src="/static/admin/img/icon-yes.svg">')
        return mark_safe('<img src="/static/admin/img/icon-no-grey.svg">')

    @admin.display(description="ihned")
    def is_ready_help(self, obj):
        if self.is_ready(obj):
            return mark_safe(
                '<img src="/static/admin/img/icon-yes.svg"> &nbsp; Nemá novou žádost o '
                "členství či RegP a lze ověřit ihned (případně se čeká jen na ověření)."
            )
        return mark_safe(
            '<img src="/static/admin/img/icon-no-grey.svg"> &nbsp; Má novou žádost o '
            "členství a/nebo RegP která pravděpodobně souvisí s žádostí o ověření."
        )


@admin.register(SupporterApplication)
class SupporterApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    show_whole_region = True
    actions = None
    preserve_filters = True

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "is_verified",
        "team_name",
        "created_by",
        "approved_by",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__parent", "created_by", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        TeamRegionListFilter,
        TeamDistrictListFilter,
    )

    fields = (
        "colored_status",
        "created_by",
        "created_at",
        "person_link",
        "forum_link",
        "is_verified",
        "team_name",
        "approved_by",
        "changed_at",
    )

    readonly_fields = fields

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()

        # poznačíme si teamy které může uživatel procesovat (pokud má nějaké
        # omezení) kvůli vypsání `process_link`
        self._process_teams = None

        # uživatelé s omezením na KS či MS mohou vidět žádosti pro celé KS a
        # podřízená MS
        regions = None

        if config.limit_by_region:
            regions = config.get_user_regions(request.user)
            self._process_teams = regions

        if config.limit_by_district:
            districts = config.get_user_districts(request.user)
            regions = [d.parent for d in districts]
            self._process_teams = districts

        if regions is not None:
            qs = qs.filter(Q(team__in=regions) | Q(team__parent__in=regions))

        return qs

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        if request.user.has_perm("applications.process_supporter"):
            return list(list_display) + ["process_link"]
        return list_display

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        if request.user.has_perm("applications.process_supporter"):
            return list(fields) + ["process_link"]
        return fields

    @admin.display(description="akce")
    def process_link(self, obj):
        if obj.status == SupporterApplication.NEW:
            if self._process_teams is None or obj.team in self._process_teams:
                return format_html(
                    '<a href="{}">zpracovat</a>',
                    reverse("admin:supporter_application_process", args=(obj.id,)),
                )
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)


@admin.register(MembershipApplication)
class MembershipApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    show_whole_region = True
    actions = None
    preserve_filters = True

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "is_verified",
        "paper_application_status",
        "is_approved_with_link",
        "has_payment",
        "is_confirmed_with_link",
        "team_name",
        "created_by",
        "approved_by",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__parent", "created_by", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        TeamRegionListFilter,
        TeamDistrictListFilter,
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "colored_status",
                    "person_link",
                    "forum_link",
                    "is_verified",
                    "team_name",
                    "paper_application_status",
                    "has_payment",
                ),
            },
        ),
        (
            "POS",
            {
                "fields": (
                    "print_pdf_link",
                    "is_approved_with_link",
                    "approved_by",
                    "acceptation_link",
                )
            },
        ),
        (
            "AO",
            {
                "fields": (
                    "is_confirmed_with_link",
                    "confirmed_by",
                )
            },
        ),
        (
            "info",
            {
                "fields": (
                    "created_by",
                    "created_at",
                    "changed_at",
                )
            },
        ),
    )

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()

        self._can_confirm_membership = request.user.has_perm(
            "applications.confirm_membership"
        )
        self._can_process_membership = request.user.has_perm(
            "applications.process_membership"
        )
        # poznačíme si teamy které může uživatel procesovat (pokud má nějaké
        # omezení) kvůli vypsání `is_approved_with_link`
        self._process_teams = None

        # uživatelé s omezením na KS či MS mohou vidět žádosti pro celé KS a
        # podřízená MS
        regions = None

        if config.limit_by_region:
            regions = config.get_user_regions(request.user)
            self._process_teams = regions

        if config.limit_by_district:
            districts = config.get_user_districts(request.user)
            regions = [d.parent for d in districts]
            self._process_teams = districts

        if regions is not None:
            qs = qs.filter(Q(team__in=regions) | Q(team__parent__in=regions))

        return qs

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        config = request.user.get_active_group_config()
        return config.filter_fieldsets(self.model, fieldsets)

    @admin.display(description="odkaz na zápis či jednání o přijetí")
    def acceptation_link(self, obj):
        if obj.acceptation_url:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                obj.acceptation_url,
                obj.acceptation_url,
            )
        return "-"

    @admin.display(description="schválena")
    def is_approved_with_link(self, obj):
        if obj.is_approved:
            return format_html('<img src="/static/admin/img/icon-yes.svg">')

        if self._can_process_membership and obj.can_be_approved():
            if self._process_teams is None or obj.team in self._process_teams:
                return format_html(
                    '<img src="/static/admin/img/icon-no.svg"> <a href="{}">schválit</a>',
                    reverse("admin:membership_application_process", args=(obj.id,)),
                )

        return format_html('<img src="/static/admin/img/icon-no.svg">')

    @admin.display(description="potvrzena")
    def is_confirmed_with_link(self, obj):
        if obj.is_confirmed:
            return format_html('<img src="/static/admin/img/icon-yes.svg">')

        if self._can_confirm_membership and obj.can_be_confirmed():
            if self._process_teams is None or obj.team in self._process_teams:
                return format_html(
                    '<img src="/static/admin/img/icon-no.svg"> <a href="{}">potvrdit</a>',
                    reverse("admin:membership_application_confirm", args=(obj.id,)),
                )

        return format_html('<img src="/static/admin/img/icon-no.svg">')

    @admin.display(description="platba", boolean=True)
    def has_payment(self, obj):
        return obj.person.last_payment is not None

    @admin.display(description="PDF pro tisk")
    def print_pdf_link(self, obj):
        if obj.status in [MembershipApplication.NEW, MembershipApplication.APPROVED]:
            if self._process_teams is None or obj.team in self._process_teams:
                if obj.is_printable:
                    return format_html(
                        '<a href="{}">prihlaska_pirati_{}.pdf</a>',
                        reverse("admin:membership_application_pdf", args=(obj.id,)),
                        obj.id,
                    )
                return "starší žádost s neúplnými daty pro tisk, přihlášku je třeba vyplnit ručně"
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)


@admin.register(PaperApplication)
class PaperApplicationAdmin(SimpleHistoryAdmin, PersonExtrasMixin, ExtraFieldsMixin):
    show_whole_region = True
    actions = None
    preserve_filters = True

    fields = (
        "status",
        "person",
        "scan_file",
        "is_in_archive",
        "created_at",
    )
    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "has_scan",
        "is_in_archive",
        "created_at",
    )
    autocomplete_fields = ("person",)
    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    list_select_related = ("person",)

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()
        if config.limit_by_region:
            qs = qs.filter(person__region__in=config.get_user_regions(request.user))
        if config.limit_by_district:
            # pro limit_by_district omezujeme dle regionu, protože PMS může
            # vidět přihlášky pro kraj
            regions = [t.parent for t in config.get_user_districts(request.user)]
            qs = qs.filter(person__region__in=regions)
        return qs

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        config = request.user.get_active_group_config()
        fields = config.filter_fields(self.model, fields)
        if (
            obj
            and not request.user.has_perm(
                "applications.view_archived_paper_applications"
            )
            and obj.status != PaperApplication.NEW
        ):
            fields.remove("scan_file")
        return fields

    def get_readonly_fields(self, request, obj=None):
        config = request.user.get_active_group_config()
        fields = config.get_readonly_fields(self.model)
        if obj and obj.status != PaperApplication.NEW:
            fields.add("person")
        return fields

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)
