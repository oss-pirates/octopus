import logging
from datetime import date, timedelta

from django.conf import settings
from django.contrib import admin, messages
from django.db.models import Count, DateField, F, Func, IntegerField, Max, Min, Q, Value
from django.db.models.functions import Cast, Coalesce
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import now
from rangefilter.filters import DateRangeFilter
from simple_history.admin import SimpleHistoryAdmin

from applications.models import (
    MembershipApplication,
    SupporterApplication,
    VerificationApplication,
)
from comments.inlines import DatedNoteAddInline, DatedNoteInline
from comments.models import DatedNote
from octopus.utils import (
    PersonExtrasMixin,
    RadioBooleanListFilter,
    bool_icon,
    bool_icon_optional,
)
from sync.actions import deactivate_person

from .filters import (
    DistrictListFilter,
    HasZulipListFilter,
    InterestTagListFilter,
    IsActiveFilter,
    IsGuestMemberListFilter,
    IsProcessedFilter,
    MemberProblemTagListFilter,
    MemberStatusListFilter,
    NalodeniTagListFilter,
    PersonAutocompleteFilter,
    PersonDistrictListFilter,
    PersonEventSyncEventsFilter,
    PersonRegionListFilter,
    ProblemTagListFilter,
    RegionListFilter,
    RegistrationFinishedFilter,
    SkillTagListFilter,
    SupporterProblemTagListFilter,
    SupporterStatusListFilter,
)
from .forms import (
    HistoryPersonForm,
    MemberProxyForm,
    NewPersonProxyForm,
    PersonContactsProxyForm,
    SupporterProxyForm,
    UsernameLockForm,
)
from .inlines import PersonEventInline
from .models import (
    InterestTag,
    MemberProxy,
    NalodeniTag,
    NewPersonProxy,
    Person,
    PersonActionLog,
    PersonConsentLog,
    PersonContactsProxy,
    PersonEvent,
    PersonEventSyncProxy,
    SkillTag,
    SupporterProxy,
    UsernameLock,
)
from .search import related_person_search

logger = logging.getLogger()


@admin.register(Person)
class PeopleAdmin(SimpleHistoryAdmin):
    change_form_template = "admin/person_change_form.html"
    form = HistoryPersonForm

    actions = ["add_recipients_to_message"]
    preserve_filters = True

    history_list_display = ("colored_status",)

    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "forum_link",
        "region",
        "district",
        "city",
    )

    list_display_links = (
        "official_last_name",
        "official_first_name",
        "username",
    )

    list_filter = (
        "status",
        RegionListFilter,
        DistrictListFilter,
        ("is_verified", RadioBooleanListFilter),
        ("has_nda", RadioBooleanListFilter),
        ("contact_by_koks", RadioBooleanListFilter),
        ("contact_for_donations", RadioBooleanListFilter),
        SkillTagListFilter,
        InterestTagListFilter,
        NalodeniTagListFilter,
        ProblemTagListFilter,
        HasZulipListFilter,
        IsGuestMemberListFilter,
        IsActiveFilter,
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "colored_status",
                    "home_team_info",
                    "guest_team_info",
                    "username",
                    "registration_email",
                    "registration_email_link",
                    "is_active",
                    "is_verified",
                    "has_nda",
                ),
            },
        ),
        (
            "jméno",
            {
                "fields": (
                    "degree_before_name",
                    "official_first_name",
                    "official_last_name",
                    "degree_after_name",
                    "display_first_name",
                    "display_last_name",
                    "is_display_name_approved",
                )
            },
        ),
        (
            "souhlasy",
            {
                "fields": (
                    "contact_by_koks",
                    "contact_for_donations",
                    "sms_voting",
                    "sms_for_cf",
                    "sms_info",
                )
            },
        ),
        (
            "tagy, dovednosti a zájmy",
            {
                "fields": (
                    "interest_tags",
                    "skill_tags",
                    "nalodeni_tags",
                )
            },
        ),
        (
            "osobní údaje",
            {
                "fields": (
                    "birth_date",
                    "age",
                    "citizenship",
                    "official_sex",
                    "gender",
                    "occupation",
                ),
            },
        ),
        (
            "kontakty",
            {
                "fields": (
                    "contact_email",
                    "contact_email_link",
                    "contact_email_visibility",
                    "phone",
                    "phone_visibility",
                    "databox_id",
                    "databox_id_visibility",
                ),
            },
        ),
        (
            "trvalá adresa",
            {
                "fields": (
                    "permanent_address_name",
                    "permanent_address_street",
                    "permanent_address_city",
                    "permanent_address_zip",
                ),
            },
        ),
        (
            "kontaktní adresa",
            {
                "fields": (
                    "contact_address_is_same",
                    "contact_address_name",
                    "contact_address_street",
                    "contact_address_city",
                    "contact_address_zip",
                    "contact_address_visibility",
                ),
            },
        ),
        (
            "členství",
            {
                "fields": (
                    "last_payment",
                    "next_payment",
                    "is_membership_banned_alt",
                    "is_supporter_banned_alt",
                ),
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
                "classes": ("collapse",),
            },
        ),
        (
            "systémové údaje",
            {
                "fields": (
                    "forum_id",
                    "forum_link",
                    "keycloak_id",
                    "keycloak_id_link",
                    "has_zulip",
                    "zulip_id",
                    "mailtrain_id",
                    "codimd_id",
                    "redmine_id",
                    "system_tags",
                    "nalodeni_db_id",
                    "nalodeni_link",
                ),
            },
        ),
        (
            "poznámka",
            {
                "fields": (
                    "problem_tags",
                    "note",
                    "history_change_reason",
                ),
            },
        ),
    )

    inlines = (PersonEventInline, DatedNoteInline, DatedNoteAddInline)

    search_fields = ["phone"]

    def get_search_results(self, request, queryset, search_term):
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= queryset.search(search_term)
        return qs, may_have_duplicates

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.select_related("region", "district", "guest_team")
        qs = qs.annotate(
            city=Coalesce(F("contact_address_city"), F("permanent_address_city"))
        )
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(district__in=request.user.get_active_districts())
        return qs

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        gconfig = request.user.get_active_group_config()
        restricted_fields = []
        if obj:
            if not obj.is_member_like:
                restricted_fields += ["sms_for_cf"]
            if not obj.is_member_like and not obj.is_supporter_like:
                restricted_fields += ["sms_info", "sms_voting"]
            if not obj.is_guest_member:
                restricted_fields += ["guest_team_info"]
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return gconfig.get_readonly_fields(self.model)

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in formset.deleted_objects:
            obj.delete()
        for instance in instances:
            if instance._state.adding:
                if isinstance(instance, PersonEvent):
                    instance.is_auto = False
                    instance.set_by = request.user
                if isinstance(instance, DatedNote):
                    instance.author = request.user
            instance.save()
        formset.save_m2m()

    @admin.action(
        permissions=["add_recipients_action"], description="přidat příjemce do zprávy"
    )
    def add_recipients_to_message(self, request, queryset):
        ids = ",".join(map(str, queryset.values_list("id", flat=True)))
        url = reverse("admin:add_recipients_to_message")
        return HttpResponseRedirect(f"{url}?person_ids={ids}")

    def has_add_recipients_action_permission(self, request):
        return request.user.has_perm("messaging.add_recipients_action")

    @admin.display(description="domácí sdružení")
    def home_team_info(self, obj):
        items = []
        if obj.region:
            items.append(obj.region.change_link())
        if obj.district:
            items.append(obj.district.change_link())
        return format_html(" — ".join(items))

    @admin.display(description="hostuje ve sdružení")
    def guest_team_info(self, obj):
        if obj.is_guest_member:
            return obj.guest_team.change_link()
        return "-"

    @admin.display(description="Registrační email")
    def registration_email_link(self, obj):
        return format_html(
            '<a href="mailto:{}" target="_blank">{}</a>',
            obj.registration_email,
            obj.registration_email,
        )

    @admin.display(description="Kontaktní email")
    def contact_email_link(self, obj):
        if obj.contact_email:
            return format_html(
                '<a href="mailto:{}" target="_blank">{}</a>',
                obj.contact_email,
                obj.contact_email,
            )
        return "-"

    @admin.display(description="Keycloak ID")
    def keycloak_id_link(self, obj):
        if obj.keycloak_id:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                settings.KEYCLOAK_PROFILE_URL.format(obj.keycloak_id),
                obj.keycloak_id,
            )
        return "-"

    @admin.display(description="Nalodění ID")
    def nalodeni_link(self, obj):
        if obj.nalodeni_db_id:
            return format_html(
                '<a href="{}" target="_blank">{}</a>',
                settings.NALODENI_PROFILE_URL.format(obj.nalodeni_db_id),
                obj.nalodeni_db_id,
            )
        return "-"

    @admin.display(description="Obec", ordering="city")
    def city(self, obj):
        return obj.city

    @admin.display(description="má Zulip")
    def has_zulip(self, obj):
        return bool_icon(obj.zulip_id is not None)


@admin.register(MemberProxy)
class MembersAdmin(PeopleAdmin):
    form = MemberProxyForm

    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "forum_link",
        "region",
        "district",
        "city",
        "membership_begin",
    )

    list_filter = (
        MemberStatusListFilter,
        RegionListFilter,
        DistrictListFilter,
        ("is_verified", RadioBooleanListFilter),
        ("has_nda", RadioBooleanListFilter),
        ("sms_voting", RadioBooleanListFilter),
        SkillTagListFilter,
        InterestTagListFilter,
        NalodeniTagListFilter,
        MemberProblemTagListFilter,
        HasZulipListFilter,
        IsGuestMemberListFilter,
        IsActiveFilter,
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.members_like()
        return qs.annotate(
            membership_begin=Max(
                "personevent__date",
                filter=Q(personevent__event=PersonEvent.Event.MEMBERSHIP_BEGIN),
            )
        )

    @admin.display(description="vznik členství", ordering="membership_begin")
    def membership_begin(self, obj):
        return obj.membership_begin


@admin.register(SupporterProxy)
class SupportersAdmin(PeopleAdmin):
    form = SupporterProxyForm

    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "forum_link",
        "region",
        "district",
        "city",
        "supporter_begin",
    )

    list_filter = (
        SupporterStatusListFilter,
        RegionListFilter,
        DistrictListFilter,
        ("has_nda", RadioBooleanListFilter),
        SkillTagListFilter,
        InterestTagListFilter,
        NalodeniTagListFilter,
        SupporterProblemTagListFilter,
        HasZulipListFilter,
        IsActiveFilter,
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.supporters_like()
        return qs.annotate(
            supporter_begin=Max(
                "personevent__date",
                filter=Q(personevent__event=PersonEvent.Event.SUPPORTER_BEGIN),
            )
        )

    @admin.display(description="vznik RegP", ordering="supporter_begin")
    def supporter_begin(self, obj):
        return obj.supporter_begin


@admin.register(NewPersonProxy)
class NewPersonAdmin(PeopleAdmin):
    form = NewPersonProxyForm

    list_display = (
        "registration_date",
        "change_link",
        "phone",
        "consents",
        "region",
        "district",
        "city",
        "forum_link",
        "applications",
        "registration_referer",
    )

    list_display_links = None

    list_filter = (
        RegistrationFinishedFilter,
        IsActiveFilter,
        RegionListFilter,
        DistrictListFilter,
        ("contact_by_koks", RadioBooleanListFilter),
        ("contact_for_donations", RadioBooleanListFilter),
        SkillTagListFilter,
        InterestTagListFilter,
        NalodeniTagListFilter,
        ProblemTagListFilter,
        HasZulipListFilter,
    )

    actions = ["deactivate"]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.annotate(
            registration_date=Coalesce(
                Cast("registration__created_at", DateField()),
                Min(
                    "personevent__date",
                    filter=Q(personevent__event=PersonEvent.Event.REGISTRATION),
                ),
            ),
            registration_is_finished=Coalesce(F("registration__is_finished"), True),
            registration_referer=Coalesce(F("registration__referer"), None),
            verification_application_cnt=Count(
                "verificationapplication",
                filter=~Q(
                    verificationapplication__status=VerificationApplication.Status.CANCELLED
                ),
            ),
            supporter_application_cnt=Count(
                "supporterapplication",
                filter=~Q(
                    supporterapplication__status=SupporterApplication.Status.CANCELLED
                ),
            ),
            membership_application_cnt=Count(
                "membershipapplication",
                filter=~Q(
                    membershipapplication__status=MembershipApplication.Status.CANCELLED
                ),
            ),
        )
        return qs.order_by("-registration_date", "-id")

    @admin.action(permissions=["deactivate_person"], description="Deaktivovat účet")
    def deactivate(self, request, queryset):
        for person in queryset:
            deactivate_person(person, request.user, "deaktivace nově registrovaných")
            messages.success(request, f"Osoba „{person}“ byla deaktivována")

    def has_deactivate_person_permission(self, request):
        return request.user.has_perm("people.deactivate_person")

    @admin.display(description="registrace", ordering="registration_date")
    def registration_date(self, obj):
        return mark_safe(
            f"{obj.registration_date} &nbsp;{bool_icon(obj.registration_is_finished)}"
        )

    @admin.display(
        description=mark_safe('<abbr title="(zapojení) (dary)">souhlasy</abbr>')
    )
    def consents(self, obj):
        if obj.registration_is_finished:
            koks, donations = obj.contact_by_koks, obj.contact_for_donations
        else:
            koks, donations = False, False
        return mark_safe(
            " ".join(
                (
                    bool_icon(koks, "lze kontaktovat - zapojení"),
                    bool_icon(donations, "lze kontaktovat - dary"),
                )
            )
        )

    @admin.display(
        description=mark_safe(
            '<abbr title="(totožnost) (RegP) (členství)">žádosti</abbr>'
        )
    )
    def applications(self, obj):
        return mark_safe(
            " ".join(
                (
                    bool_icon_optional(
                        obj.verification_application_cnt > 0, "ověření totožnosti"
                    ),
                    bool_icon_optional(
                        obj.supporter_application_cnt > 0, "registrace příznivcem"
                    ),
                    bool_icon_optional(
                        obj.membership_application_cnt > 0, "stát se členem"
                    ),
                )
            )
        )

    @admin.display(description="karta")
    def registration_referer(self, obj):
        return obj.registration_referer or ""


@admin.register(PersonContactsProxy)
class PersonContactsProxyAdmin(PeopleAdmin):
    form = PersonContactsProxyForm

    list_display = (
        "change_link",
        "first_available_email",
        "phone",
        "age",
        "region",
        "district",
        "city",
        "forum_link",
    )

    list_display_links = None

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.annotate(
            age=Func(
                Value("year"),
                Func(Value(now().date()), F("birth_date"), function="age"),
                function="date_part",
                output_field=IntegerField(),
            ),
            city=Coalesce(F("contact_address_city"), F("permanent_address_city")),
        )
        return qs

    @admin.display(description="věk", ordering="age")
    def age(self, obj):
        if obj.birth_date:
            return obj.age
        return "-"

    @admin.display(description="Obec", ordering="city")
    def city(self, obj):
        return obj.city


@admin.register(PersonEvent)
class PersonEventAdmin(admin.ModelAdmin, PersonExtrasMixin):
    actions = None
    preserve_filters = True

    list_display = (
        "date",
        "event",
        "person_link",
        "note",
        "is_auto",
        "set_by",
        "created_at",
    )
    list_filter = (
        ("date", DateRangeFilter),
        "event",
        ("is_auto", RadioBooleanListFilter),
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.select_related("person", "set_by")
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=request.user.get_active_districts())
        return qs

    def get_rangefilter_date_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)


@admin.register(PersonEventSyncProxy)
class PersonEventSyncProxyAdmin(PersonEventAdmin):
    FILTER_EVENTS = (
        PersonEvent.Event.SUSPENSION_PAYMENT,
        PersonEvent.Event.SUSPENSION_PAYMENT_END,
    )

    list_display = (
        "date",
        "is_processed",
        "event",
        "person_link",
        "forum_link",
        "note",
        "is_auto",
        "set_by",
        "created_at",
    )

    list_filter = (
        ("date", DateRangeFilter),
        IsProcessedFilter,
        PersonEventSyncEventsFilter,
        ("is_auto", RadioBooleanListFilter),
    )

    actions = ["mark_as_processed", "mark_as_not_processed"]

    @admin.action(description="Označit jako zpracované")
    def mark_as_processed(self, request, queryset):
        queryset.update(is_processed=True)

    @admin.action(description="Zrušit označení jako zpracované")
    def mark_as_not_processed(self, request, queryset):
        queryset.update(is_processed=False)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(event__in=self.FILTER_EVENTS)

    @admin.display(description="ID ve fóru")
    def forum_link(self, obj):
        return obj.person.forum_link()


@admin.register(InterestTag)
class InterestTagAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("name", "person_count")
    fields = ("name", "person_count")
    readonly_fields = ("person_count",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(person_count=Count("person", distinct=True))

    @admin.display(description="osob s tagem", ordering="person_count")
    def person_count(self, obj):
        url = reverse("admin:people_person_changelist")
        return format_html(
            '<a href="{}?interest_tag={}">{}</a>', url, obj.slug, obj.person_count
        )


@admin.register(SkillTag)
class SkillTagAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("name", "person_count")
    fields = ("name", "person_count")
    readonly_fields = ("person_count",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(person_count=Count("person", distinct=True))

    @admin.display(description="osob s tagem", ordering="person_count")
    def person_count(self, obj):
        url = reverse("admin:people_person_changelist")
        return format_html(
            '<a href="{}?skill_tag={}">{}</a>', url, obj.slug, obj.person_count
        )


@admin.register(NalodeniTag)
class NalodeniTagAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True

    list_display = ("name", "person_count")
    fields = ("name", "person_count")
    readonly_fields = ("person_count",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(person_count=Count("person", distinct=True))

    @admin.display(description="osob s tagem", ordering="person_count")
    def person_count(self, obj):
        url = reverse("admin:people_person_changelist")
        return format_html(
            '<a href="{}?nalodeni_tag={}">{}</a>', url, obj.slug, obj.person_count
        )


@admin.register(PersonActionLog)
class PersonActionLogAdmin(admin.ModelAdmin, PersonExtrasMixin):
    actions = None
    preserve_filters = True

    list_display = (
        "created_at",
        "action",
        "person_link",
        "username",
        "previous_username",
        "forum_link",
        "keycloak_link",
        "user_info",
    )

    list_filter = ("action",)

    fieldsets = [
        (None, {"fields": ("created_at", "action", "user_info", "note")}),
        (
            "osoba",
            {
                "fields": (
                    "person_link",
                    "username",
                    "previous_username",
                )
            },
        ),
        (
            "IDčka",
            {
                "fields": (
                    "octopus_id",
                    "forum_id",
                    "forum_link",
                    "keycloak_id",
                    "keycloak_link",
                    "zulip_id",
                    "mailtrain_id",
                    "codimd_id",
                )
            },
        ),
    ]

    search_fields = ["username", "previous_username", "keycloak_id"]

    def get_search_results(self, request, queryset, search_term):
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= related_person_search(queryset, search_term)
        return qs, may_have_duplicates

    @admin.display(description="Fórum ID")
    def forum_link(self, obj):
        if obj.forum_id:
            return format_html(
                '<a href="{}{}" target="_blank">{}</a>',
                settings.FORUM_PROFILE_URL,
                obj.forum_id,
                obj.forum_id,
            )
        return "-"

    @admin.display(description="Keycloak ID")
    def keycloak_link(self, obj):
        if obj.keycloak_id:
            return format_html(
                '<a href="{}" target="_blank">{}...{}</a>',
                settings.KEYCLOAK_PROFILE_URL.format(obj.keycloak_id),
                obj.keycloak_id[:3],
                obj.keycloak_id[-3:],
            )
        return "-"


@admin.register(UsernameLock)
class UsernameLockAdmin(admin.ModelAdmin, PersonExtrasMixin):
    form = UsernameLockForm

    actions = None
    preserve_filters = True

    list_display = (
        "username",
        "created_at",
        "person_link",
        "email_account_link",
    )

    list_filter = (PersonAutocompleteFilter,)

    search_fields = ["username"]

    def get_search_results(self, request, queryset, search_term):
        qs, may_have_duplicates = super().get_search_results(
            request, queryset.all(), search_term
        )
        qs |= related_person_search(queryset, search_term)
        return qs, may_have_duplicates

    def get_fields(self, request, obj=None):
        if obj:
            return ("username", "person", "email_account_link", "note", "created_at")
        return ("username", "person", "email_account", "note")

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = ["created_at", "email_account_link"]
        if obj:
            readonly_fields += ["username", "person"]
        return readonly_fields

    @admin.display(description="Emailový účet")
    def email_account_link(self, obj):
        if obj.email_account:
            url = reverse(
                "admin:emails_emailaccount_change", args=(obj.email_account.id,)
            )
            return format_html('<a href="{}">{}</a>', url, obj.email_account)
        return "-"


@admin.register(PersonConsentLog)
class PersonConsentLogAdmin(admin.ModelAdmin, PersonExtrasMixin):
    actions = None
    preserve_filters = True

    list_display = (
        "created_at",
        "person_link",
        "person_search_icon",
        "consent",
        "action_with_icon",
    )

    list_filter = (
        ("created_at", DateRangeFilter),
        "consent",
        "action",
        PersonAutocompleteFilter,
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    fields = ("person_link", "consent", "action_with_icon", "created_at")

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request

        qs = super().get_queryset(request)
        qs = qs.select_related("person")
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=request.user.get_active_districts())
        return qs

    def get_rangefilter_date_default(self, request):
        return (lambda: date.today() - timedelta(days=7), date.today)

    @admin.display(description="akce", ordering="action")
    def action_with_icon(self, obj):
        return mark_safe(
            f"{bool_icon(obj.action == PersonConsentLog.Action.GIVE)} {obj.get_action_display()}"
        )
