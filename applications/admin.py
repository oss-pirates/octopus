import re
from datetime import date, timedelta

from django.contrib import admin, messages
from django.db.models import Count, Q
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import (
    PersonExtrasMixin,
    bool_icon_alt,
    bool_icon_optional,
    get_verbose_name,
)
from people.filters import PersonDistrictListFilter, PersonRegionListFilter
from people.models import Person, PersonEvent
from people.search import related_person_search

from .filters import (
    ApplicationDistrictListFilter,
    ApplicationRegionListFilter,
    IsReadyListFilter,
    PersonHasPaymentFilter,
    PersonIsVerifiedFilter,
)
from .models import (
    MembershipApplication,
    PaperApplication,
    SupporterApplication,
    VerificationApplication,
)

DEACTIVATION_INFO = "V případě, že se s osobou nejlze spojit, můžete žádost změnit na neaktivní. Nebude pak „strašit“ mezi novými žádostmi a nebude započítána mezi nevyřešené žádosti v emailových upozorněních."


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

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name_with_change(self, obj):
        if obj.person.status == Person.Status.PERSON:
            url = reverse("admin:person_actions", args=(obj.person.id,))
            return format_html(
                '{} (<a href="{}">změna v akcích osoby</a>)',
                obj.team.full_name(),
                url,
            )
        return obj.team.full_name()

    @admin.display(description="ID ve fóru")
    def forum_link(self, obj):
        return obj.person.forum_link()


@admin.register(VerificationApplication)
class VerificationApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    preserve_filters = True

    actions = ["new_to_inactive", "inactive_to_new"]

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "is_ready_icon",
        "team_name",
        "approved_by",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__region", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        IsReadyListFilter,
        ApplicationRegionListFilter,
        ApplicationDistrictListFilter,
    )

    readonly_fields = (
        "colored_status",
        "deactivation_link",
        "created_by",
        "created_at",
        "person_link",
        "forum_link",
        "is_ready_help",
        "team_name",
        "team_name_with_change",
        "approved_by",
        "changed_at",
    )

    # to show search box
    search_fields = ["id"]

    @admin.action(
        permissions=["deactivate_verificationapplication"],
        description="změnit z nové na neaktivní",
    )
    def new_to_inactive(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == VerificationApplication.Status.NEW:
                application.deactivate(request.user)
                messages.success(request, f"{application} byla změněna na neaktivní.")
            else:
                messages.error(
                    request,
                    f"{application} není nová. Na neaktivní lze změnit pouze nové žádosti.",
                )

    @admin.action(
        permissions=["deactivate_verificationapplication"],
        description="změnit z neaktivní na novou",
    )
    def inactive_to_new(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == VerificationApplication.Status.INACTIVE:
                application.status = VerificationApplication.Status.NEW
                application.save()
                messages.success(request, f"{application} byla změněna na novou.")
            else:
                messages.error(
                    request,
                    f"{application} není neaktivní. Na novou lze změnit pouze neaktivní žádosti.",
                )

    def has_deactivate_verificationapplication_permission(self, request):
        return request.user.has_perm("applications.deactivate_verificationapplication")

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        # poznačíme si request kvůli generování process_link
        self.request = request

        qs = super().get_queryset(request)
        gconfig = request.user.get_active_group_config()

        if gconfig.limit_view_by_region(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(Q(team__in=regions) | Q(team__region__in=regions))

        if gconfig.limit_view_by_region_only(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(team__in=regions)

        if gconfig.limit_view_by_district(self.model):
            districts = request.user.get_active_districts()
            qs = qs.filter(team__in=districts)

        # hromadně anotujeme pro efektivnější is_ready
        qs = qs.annotate(
            new_membership_applications_count=Count(
                "person__membershipapplication",
                distinct=True,
                filter=Q(
                    person__membershipapplication__status=MembershipApplication.Status.NEW
                ),
            ),
            new_supporter_applications_count=Count(
                "person__supporterapplication",
                distinct=True,
                filter=Q(
                    person__supporterapplication__status=SupporterApplication.Status.NEW
                ),
            ),
        )

        return qs

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        if request.user.has_perm("applications.process_verification"):
            return list(list_display) + ["process_link"]
        return list_display

    def get_fieldsets(self, request, obj=None):
        if request.user.has_perm("applications.process_verification"):
            process_fields = ("is_ready_help", "approved_by", "process_link")
        else:
            process_fields = (
                "is_ready_help",
                "approved_by",
            )

        fieldsets = [
            (
                None,
                {
                    "fields": [
                        "colored_status",
                        "person_link",
                        "forum_link",
                        "is_verified",
                        "team_name_with_change",
                    ]
                },
            ),
            ("zpracovat", {"fields": process_fields}),
            (
                "info",
                {"fields": ("created_by", "created_at", "changed_at")},
            ),
        ]

        if obj and obj.can_deactivate(request.user):
            fieldsets += [
                (
                    "neaktivita",
                    {
                        "description": DEACTIVATION_INFO,
                        "fields": ("deactivation_link",),
                    },
                )
            ]

        return fieldsets

    @admin.display(description="akce")
    def process_link(self, obj):
        if obj.status == VerificationApplication.Status.NEW:
            if obj.person == self.request.user.person:
                return format_html('<abbr title="nemůžete ověřit sebe">nelze</abbr>')
            return format_html(
                '<a href="{}">ověřit</a>',
                reverse("admin:verification_process", args=(obj.id,)),
            )
        return "-"

    @admin.display(description="neaktivita")
    def deactivation_link(self, obj):
        if obj.status == VerificationApplication.Status.NEW:
            return format_html(
                '<a href="{}">změnit na neaktivní</a>',
                reverse("admin:verification_deactivate", args=(obj.id,)),
            )
        if obj.status == VerificationApplication.Status.INACTIVE:
            return format_html(
                '<a href="{}">změnit na novou</a>',
                reverse("admin:verification_reactivate", args=(obj.id,)),
            )
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    def is_ready(self, obj):
        if obj.status != VerificationApplication.Status.NEW:
            return False
        if hasattr(obj, "new_supporter_applications_count"):
            if obj.new_supporter_applications_count:
                return False
            if obj.new_membership_applications_count:
                return False
        else:
            if SupporterApplication.objects.filter(
                person=obj.person, status=SupporterApplication.Status.NEW
            ).exists():
                return False
            if MembershipApplication.objects.filter(
                person=obj.person, status=MembershipApplication.Status.NEW
            ).exists():
                return False
        return True

    @admin.display(description="ihned")
    def is_ready_icon(self, obj):
        return bool_icon_optional(self.is_ready(obj))

    @admin.display(description="ihned")
    def is_ready_help(self, obj):
        icon = self.is_ready_icon(obj)
        if self.is_ready(obj):
            return mark_safe(
                f"{icon} &nbsp; Nemá novou žádost o členství či RegP a lze ověřit ihned (případně se čeká jen na ověření)."
            )
        return mark_safe(
            f"{icon} &nbsp; Má novou žádost o členství a/nebo RegP která pravděpodobně souvisí s žádostí o ověření."
        )


@admin.register(SupporterApplication)
class SupporterApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    preserve_filters = True

    actions = ["new_to_inactive", "inactive_to_new"]

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "is_verified",
        "team_name",
        "approved_by",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__region", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        PersonIsVerifiedFilter,
        ApplicationRegionListFilter,
        ApplicationDistrictListFilter,
    )

    readonly_fields = (
        "colored_status",
        "deactivation_link",
        "created_by",
        "created_at",
        "person_link",
        "forum_link",
        "is_verified",
        "team_name",
        "team_name_with_change",
        "approved_by",
        "changed_at",
    )

    # to show search box
    search_fields = ["id"]

    @admin.action(
        permissions=["deactivate_supporterapplication"],
        description="změnit z nové na neaktivní",
    )
    def new_to_inactive(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == SupporterApplication.Status.NEW:
                application.deactivate(request.user)
                messages.success(request, f"{application} byla změněna na neaktivní.")
            else:
                messages.error(
                    request,
                    f"{application} není nová. Na neaktivní lze změnit pouze nové žádosti.",
                )

    @admin.action(
        permissions=["deactivate_supporterapplication"],
        description="změnit z neaktivní na novou",
    )
    def inactive_to_new(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == SupporterApplication.Status.INACTIVE:
                application.status = SupporterApplication.Status.NEW
                application.save()
                messages.success(request, f"{application} byla změněna na novou.")
            else:
                messages.error(
                    request,
                    f"{application} není neaktivní. Na novou lze změnit pouze neaktivní žádosti.",
                )

    def has_deactivate_supporterapplication_permission(self, request):
        return request.user.has_perm("applications.deactivate_supporterapplication")

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        gconfig = request.user.get_active_group_config()

        # poznačíme si request kvůli process_link()
        self.request = request

        if gconfig.limit_view_by_region(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(Q(team__in=regions) | Q(team__region__in=regions))

        if gconfig.limit_view_by_region_only(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(team__in=regions)

        if gconfig.limit_view_by_district(self.model):
            districts = request.user.get_active_districts()
            qs = qs.filter(team__in=districts)

        return qs

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        if request.user.has_perm("applications.process_supporter"):
            return list(list_display) + ["process_link"]
        return list_display

    def get_fieldsets(self, request, obj=None):
        if obj and obj.status == SupporterApplication.Status.REJECTED:
            process_fields = ("approved_by", "rejection_reason")
        elif request.user.has_perm("applications.process_supporter"):
            process_fields = ("approved_by", "process_link")
        else:
            process_fields = ("approved_by",)

        fieldsets = [
            (
                None,
                {
                    "fields": [
                        "colored_status",
                        "person_link",
                        "forum_link",
                        "is_verified",
                        "team_name_with_change",
                    ]
                },
            ),
            ("POS", {"fields": process_fields}),
            (
                "info",
                {"fields": ("created_by", "created_at", "changed_at")},
            ),
        ]

        if obj and obj.can_deactivate(request.user):
            fieldsets += [
                (
                    "neaktivita",
                    {
                        "description": DEACTIVATION_INFO,
                        "fields": ("deactivation_link",),
                    },
                )
            ]

        return fieldsets

    @admin.display(description="akce")
    def process_link(self, obj):
        if obj.status == SupporterApplication.Status.NEW:
            if obj.can_process(self.request.user):
                return format_html(
                    '<a href="{}">zpracovat</a> | <a href="{}">zamítnout</a>',
                    reverse("admin:supporter_application_process", args=(obj.id,)),
                    reverse("admin:supporter_application_reject", args=(obj.id,)),
                )
        return "-"

    @admin.display(description="neaktivita")
    def deactivation_link(self, obj):
        if obj.status == SupporterApplication.Status.NEW:
            return format_html(
                '<a href="{}">změnit na neaktivní</a>',
                reverse("admin:supporter_application_deactivate", args=(obj.id,)),
            )
        if obj.status == SupporterApplication.Status.INACTIVE:
            return format_html(
                '<a href="{}">změnit na novou</a>',
                reverse("admin:supporter_application_reactivate", args=(obj.id,)),
            )
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)


@admin.register(MembershipApplication)
class MembershipApplicationAdmin(
    SimpleHistoryAdmin, ExtraFieldsMixin, PersonExtrasMixin
):
    preserve_filters = True

    actions = ["new_to_inactive", "inactive_to_new"]

    history_list_display = ("colored_status",)

    list_display = (
        "detail_link",
        "colored_status",
        "person_link",
        "forum_link",
        "redmine_issue_link_short",
        "is_verified",
        "paper_application_status",
        "is_approved_with_link",
        "has_payment",
        "is_confirmed_with_link",
        "team_name",
        "created_at",
        "changed_at",
    )

    list_display_links = ("detail_link",)

    list_select_related = ("person", "team__region", "approved_by")

    list_filter = (
        ("created_at", DateRangeFilter),
        "status",
        PersonIsVerifiedFilter,
        PersonHasPaymentFilter,
        ApplicationRegionListFilter,
        ApplicationDistrictListFilter,
    )

    # to show search box
    search_fields = ["id"]

    @admin.action(
        permissions=["deactivate_membershipapplication"],
        description="změnit z nové na neaktivní",
    )
    def new_to_inactive(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == MembershipApplication.Status.NEW:
                application.deactivate(request.user)
                messages.success(request, f"{application} byla změněna na neaktivní.")
            else:
                messages.error(
                    request,
                    f"{application} není nová. Na neaktivní lze změnit pouze nové žádosti.",
                )

    @admin.action(
        permissions=["deactivate_membershipapplication"],
        description="změnit z neaktivní na novou",
    )
    def inactive_to_new(self, request, queryset):
        for application in queryset.all():
            if not application.can_deactivate(request.user):
                messages.error(request, f"Nemáte oprávnění měnit {application}.")
                continue

            if application.status == MembershipApplication.Status.INACTIVE:
                application.status = MembershipApplication.Status.NEW
                application.save()
                messages.success(request, f"{application} byla změněna na novou.")
            else:
                messages.error(
                    request,
                    f"{application} není neaktivní. Na novou lze změnit pouze neaktivní žádosti.",
                )

    def has_deactivate_membershipapplication_permission(self, request):
        return request.user.has_perm("applications.deactivate_membershipapplication")

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        gconfig = request.user.get_active_group_config()

        # poznačíme si request kvůli process_link()
        self.request = request

        if gconfig.limit_view_by_region(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(Q(team__in=regions) | Q(team__region__in=regions))

        if gconfig.limit_view_by_region_only(self.model):
            regions = request.user.get_active_regions()
            qs = qs.filter(team__in=regions)

        if gconfig.limit_view_by_district(self.model):
            districts = request.user.get_active_districts()
            qs = qs.filter(team__in=districts)

        return qs

    def get_fieldsets(self, request, obj=None):
        fieldsets = [
            (
                None,
                {
                    "fields": (
                        "colored_status",
                        "person_link",
                        "team_name_with_change",
                        "has_payment",
                        "redmine_issue_url",
                        "redmine_issue_link",
                    )
                },
            )
        ]

        if obj and obj.is_outdated:
            fieldsets += [
                (
                    "papírová přihláška",
                    {
                        "description": "starší žádost s neúplnými daty pro tisk, přihlášku je třeba vyplnit ručně",
                        "fields": ("paper_application_status",),
                    },
                )
            ]

        fieldsets += [
            (
                "podrobnosti osoby",
                {
                    "fields": (
                        "is_verified",
                        "has_been_expulsed",
                        "permanent_address",
                        "forum_link",
                    )
                },
            ),
            (
                "důvěrné údaje z přihlášky",
                {
                    "description": "pro přihlášky starší 18.9.2021 jsou tyto údaje v archivu papírových přihlášek a jejich scanů",
                    "fields": (
                        "applying_first_time",
                        "past_political_membership",
                        "criminal_record",
                    ),
                },
            ),
        ]

        if obj and obj.status == MembershipApplication.Status.REJECTED:
            fieldsets += [
                (
                    "POS",
                    {
                        "fields": (
                            "approved_by",
                            "acceptation_url",
                            "acceptation_link",
                            "rejection_reason",
                        )
                    },
                ),
            ]
        else:
            fieldsets += [
                (
                    "POS",
                    {
                        "fields": (
                            "is_approved_with_link",
                            "approved_by",
                            "acceptation_url",
                            "acceptation_link",
                        )
                    },
                ),
            ]

        if obj and obj.is_approved:
            fieldsets += [
                (
                    "pokyny k platbě členského příspěvku",
                    {
                        "fields": ("payment_vs", "payment_ss", "payment_note"),
                        "classes": ("collapse",),
                    },
                ),
            ]

        fieldsets += [
            (
                "AO",
                {"fields": ("is_confirmed_with_link", "confirmed_by")},
            ),
            (
                "info",
                {"fields": ("created_by", "created_at", "changed_at")},
            ),
        ]

        if obj and obj.can_deactivate(request.user):
            fieldsets += [
                (
                    "neaktivita",
                    {
                        "description": DEACTIVATION_INFO,
                        "fields": ("deactivation_link",),
                    },
                )
            ]

        gconfig = request.user.get_active_group_config()

        restricted_fields = []
        if obj:
            if obj.status in [
                MembershipApplication.Status.NEW,
                MembershipApplication.Status.APPROVED,
            ] and obj.can_process(request.user):
                restricted_fields.append("acceptation_link")
            else:
                restricted_fields.append("acceptation_url")

            if self.has_change_permission(request, obj):
                restricted_fields.append("redmine_issue_link")
            else:
                restricted_fields.append("redmine_issue_url")

        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return gconfig.get_readonly_fields(self.model)

    def has_change_permission(self, request, obj=None):
        can_change = super().has_change_permission(request, obj)

        if can_change and obj:
            gconfig = request.user.get_active_group_config()

            if gconfig.limit_change_by_region(self.model):
                regions = request.user.get_active_regions()
                return obj.team in regions or obj.team.region in regions

            if gconfig.limit_change_by_region_only(self.model):
                regions = request.user.get_active_regions()
                return obj.team in regions

            if gconfig.limit_change_by_district(self.model):
                districts = request.user.get_active_districts()
                return obj.team in districts

        return can_change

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

        if obj.can_be_approved() and obj.can_process(self.request.user):
            return format_html(
                '<img src="/static/admin/img/icon-no.svg"> <a href="{}">schválit</a> | <a href="{}">zamítnout</a>',
                reverse("admin:membership_application_process", args=(obj.id,)),
                reverse("admin:membership_application_reject", args=(obj.id,)),
            )

        return format_html('<img src="/static/admin/img/icon-no.svg">')

    @admin.display(description="potvrzena")
    def is_confirmed_with_link(self, obj):
        if obj.is_confirmed:
            return format_html('<img src="/static/admin/img/icon-yes.svg">')

        if obj.can_confirm(self.request.user) and obj.can_be_confirmed():
            return format_html(
                '<img src="/static/admin/img/icon-no.svg"> <a href="{}">potvrdit</a>',
                reverse("admin:membership_application_confirm", args=(obj.id,)),
            )

        return format_html('<img src="/static/admin/img/icon-no.svg">')

    @admin.display(description="platba", boolean=True)
    def has_payment(self, obj):
        return obj.person.last_payment is not None

    @admin.display(description="VS")
    def payment_vs(self, obj):
        return obj.person.payment_instructions["variable_symbol"]

    @admin.display(description="SS")
    def payment_ss(self, obj):
        return obj.person.payment_instructions["specific_symbol"]

    @admin.display(description="poznámka")
    def payment_note(self, obj):
        return obj.person.payment_instructions["note"]

    @admin.display(description="odkaz na podání v Redmine")
    def redmine_issue_link(self, obj):
        if obj.redmine_issue_url:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                obj.redmine_issue_url,
                obj.redmine_issue_url,
            )
        return "-"

    @admin.display(description="Redmine")
    def redmine_issue_link_short(self, obj):
        if obj.redmine_issue_url:
            match = re.match(
                r".+/issues/(?P<issue_number>\d+).*", obj.redmine_issue_url
            )
            if match:
                label = f"#{match.group('issue_number')}"
            else:
                label = obj.redmine_issue_url
            return format_html(
                '<a href="{}" target="_blank">{}</a>', obj.redmine_issue_url, label
            )
        return "-"

    @admin.display(description="neaktivita")
    def deactivation_link(self, obj):
        if obj.status == MembershipApplication.Status.NEW:
            return format_html(
                '<a href="{}">změnit na neaktivní</a>',
                reverse("admin:membership_application_deactivate", args=(obj.id,)),
            )
        if obj.status == MembershipApplication.Status.INACTIVE:
            return format_html(
                '<a href="{}">změnit na novou</a>',
                reverse("admin:membership_application_reactivate", args=(obj.id,)),
            )
        return "-"

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    @admin.display(description="v minulosti vyloučena")
    def has_been_expulsed(self, obj):
        return bool_icon_alt(
            obj.person.personevent_set.filter(
                event=PersonEvent.Event.MEMBERSHIP_EXPULSED
            ).exists()
        )

    @admin.display(description="adresa bydliště")
    def permanent_address(self, obj):
        return obj.person.permanent_address_in_line

    @admin.display(description=get_verbose_name(Person, "criminal_record"))
    def criminal_record(self, obj):
        return obj.person.criminal_record

    @admin.display(description=get_verbose_name(Person, "past_political_membership"))
    def past_political_membership(self, obj):
        return obj.person.past_political_membership

    @admin.display(description=get_verbose_name(Person, "applying_first_time"))
    def applying_first_time(self, obj):
        return obj.person.applying_first_time


@admin.register(PaperApplication)
class PaperApplicationAdmin(SimpleHistoryAdmin, PersonExtrasMixin, ExtraFieldsMixin):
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
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=request.user.get_active_districts())
        return qs

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        gconfig = request.user.get_active_group_config()
        fields = gconfig.filter_fields(self.model, fields)
        if (
            obj
            and not request.user.has_perm(
                "applications.view_archived_paper_applications"
            )
            and obj.status != PaperApplication.Status.NEW
        ):
            fields.remove("scan_file")
        return fields

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        fields = gconfig.get_readonly_fields(self.model)
        if obj and obj.status != PaperApplication.Status.NEW:
            fields.add("person")
        return fields

    def get_rangefilter_created_at_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)
