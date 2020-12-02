from django.contrib import admin
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin

from organization.models import Team

from .forms import HistoryPersonForm
from .models import Person, PersonEvent

STATUS_COLORS = {
    Person.PERSON: "333333",
    Person.SUPPORTER: "0000AA",
    Person.MEMBER: "008800",
    Person.SUSPENDED_MEMBER: "EE8800",
    Person.SUSPENDED_SUPPORTER: "FF0088",
    Person.DEAD: "888888",
}

MANUAL_EVENTS_AO = [
    PersonEvent.VERIFICATION_CANCELLED,
    PersonEvent.VERIFICATION_DONE,  # TODO tohle je tu jen dočasně na hraní
    PersonEvent.SUPPORTER_ACCEPTED,
    PersonEvent.SUPPORTER_END,
    PersonEvent.SUPPORTER_BAN,
    PersonEvent.SUPPORTER_SUSPENSION_BEGIN,
    PersonEvent.SUPPORTER_SUSPENSION_END,
    PersonEvent.MEMBERSHIP_ACCEPTED,
    PersonEvent.MEMBERSHIP_APPLICATION,
    PersonEvent.MEMBERSHIP_END,
    PersonEvent.MEMBERSHIP_EXPULSED,
    PersonEvent.MEMBERSHIP_BAN,
    PersonEvent.SUSPENSION_BEGIN,
    PersonEvent.SUSPENSION_END,
    PersonEvent.PAYMENT_DONE,
    PersonEvent.DEATH,
]

NONE = "none"


class PersonEventInline(admin.TabularInline):
    model = PersonEvent
    verbose_name_plural = "události"
    extra = 0
    can_delete = False
    fields = (
        "date",
        "event",
        "note",
        "is_auto",
        "set_by",
        "created_at",
    )
    readonly_fields = (
        "is_auto",
        "set_by",
        "created_at",
    )
    ordering = ("date", "created_at")

    def has_add_permission(self, request, obj=None):
        if obj and obj.status != Person.DEAD:
            return True
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def get_formset(self, request, obj=None, **kwargs):
        # potřebujeme si uložit `obj` např. pro `formfield_for_choice_field`
        self._parent_obj = obj
        return super().get_formset(request, obj, **kwargs)

    def formfield_for_choice_field(self, db_field, request, **kwargs):
        if db_field.name == "event":
            # TODO omezit podle role uživatele (AO, PKS, ...)
            kwargs["choices"] = [
                ch
                for ch in PersonEvent.EVENT_CHOICES
                if ch[0] in MANUAL_EVENTS_AO
                and self._parent_obj.can_event_happen(ch[0])
            ]
        return super().formfield_for_choice_field(db_field, request, **kwargs)


@admin.register(Person)
class PeopleAdmin(SimpleHistoryAdmin):
    form = HistoryPersonForm

    actions = None
    preserve_filters = True

    history_list_display = ("colored_status",)

    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_link",
    )

    list_display_links = (
        "official_last_name",
        "official_first_name",
        "username",
        "registration_email",
    )

    list_filter = ("status", "is_verified")

    search_fields = (
        "official_first_name",
        "official_last_name",
        "display_first_name",
        "display_last_name",
        "registration_email",
        "username",
    )

    ordering = (
        "official_last_name",
        "official_first_name",
        "id",
    )

    readonly_fields = (
        "colored_status",
        "is_verified",
        "is_membership_banned",
        "is_supporter_banned",
        "people_db_id",
        "last_payment",
        "next_payment",
        "forum_link",
        "team_info",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "colored_status",
                    "team_info",
                    ("username", "registration_email"),
                ),
            },
        ),
        (
            "jméno",
            {
                "fields": (
                    ("official_first_name", "official_last_name"),
                    ("display_first_name", "display_last_name"),
                    ("degree_before_name", "degree_after_name"),
                    "is_verified",
                )
            },
        ),
        (
            "osobní údaje",
            {
                "classes": ("collapse",),
                "fields": (
                    "birth_date",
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
                "classes": ("collapse",),
                "fields": (
                    ("contact_email", "contact_email_visibility"),
                    ("phone", "phone_visibility"),
                    ("databox_id", "databox_id_visibility"),
                ),
            },
        ),
        (
            "trvalá a kontaktní adresa",
            {
                "classes": ("collapse",),
                "fields": (
                    ("permanent_address_name", "contact_address_name"),
                    ("permanent_address_street", "contact_address_street"),
                    ("permanent_address_city", "contact_address_city"),
                    ("permanent_address_zip", "contact_address_zip"),
                    "contact_address_visibility",
                ),
            },
        ),
        (
            "systémové údaje",
            {
                "classes": ("collapse",),
                "fields": (
                    ("forum_id", "forum_link"),
                    "people_db_id",
                ),
            },
        ),
        (
            "členství",
            {
                "classes": ("collapse",),
                "fields": (
                    "application_exists",
                    "last_payment",
                    "next_payment",
                    "is_membership_banned",
                    "is_supporter_banned",
                ),
            },
        ),
        (
            "poznámka",
            {
                "fields": ("note", "history_change_reason"),
            },
        ),
    )

    radio_fields = {"application_exists": admin.HORIZONTAL}

    inlines = (PersonEventInline,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in formset.deleted_objects:
            obj.delete()
        for instance in instances:
            if isinstance(instance, PersonEvent):
                instance.is_auto = False
                instance.set_by = request.user
            instance.save()
        formset.save_m2m()

    def colored_status(self, obj):
        return format_html(
            '<span style="color: #{};">{}</span>',
            STATUS_COLORS[obj.status],
            obj.get_status_display(),
        )

    colored_status.short_description = "status"
    colored_status.admin_order_field = "status"

    def forum_link(self, obj):
        if obj.forum_id:
            return format_html(
                '<a href="https://forum.pirati.cz/memberlist.php?mode=viewprofile&u={}" target="_blank">{}</a>',
                obj.forum_id,
                obj.forum_id,
            )
        return "-"

    forum_link.short_description = "ID ve fóru"
    forum_link.admin_order_field = "forum_id"

    def team_info(self, obj):
        info = []
        if obj.region:
            info.append(obj.region.name)
        if obj.district:
            info.append(obj.district.name)
        return " — ".join(info)

    team_info.short_description = "sdružení"


class RegionListFilter(admin.SimpleListFilter):
    title = "krajské sdružení"
    parameter_name = "region"

    def lookups(self, request, model_admin):
        choices = Team.objects.filter(type=Team.KS).values_list("id", "name")
        return list(choices) + [(NONE, "bez zařazení")]

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(region_id__isnull=True)
            return queryset.filter(region_id=self.value())
        return queryset


class DistrictListFilter(admin.SimpleListFilter):
    title = "místní sdružení"
    parameter_name = "district"

    def lookups(self, request, model_admin):
        if "region" in request.GET:
            region_id = request.GET["region"]
            if region_id != NONE:
                choices = Team.objects.filter(
                    type=Team.MS, parent_id=region_id
                ).values_list("id", "name")
                return list(choices) + [(NONE, "bez zařazení")]
        return []

    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(district_id__isnull=True)
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(district_id=self.value())
        return queryset


class MemberProxy(Person):
    class Meta:
        proxy = True
        verbose_name = "člen"
        verbose_name_plural = "členové"


class MemberProxyForm(HistoryPersonForm):
    class Meta(HistoryPersonForm.Meta):
        model = MemberProxy


class MemberStatusListFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [
            choice
            for choice in Person.STATUS_CHOICES
            if choice[0] in (Person.MEMBER, Person.SUSPENDED_MEMBER)
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status__exact=self.value())
        return queryset


@admin.register(MemberProxy)
class MembersAdmin(PeopleAdmin):
    form = MemberProxyForm

    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_link",
        "region",
        "district",
    )
    list_filter = (
        MemberStatusListFilter,
        "is_verified",
        RegionListFilter,
        DistrictListFilter,
        "application_exists",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(status__in=[Person.MEMBER, Person.SUSPENDED_MEMBER])


class SupporterProxy(Person):
    class Meta:
        proxy = True
        verbose_name = "RegP"
        verbose_name_plural = "RegP"


class SupporterStatusListFilter(admin.SimpleListFilter):
    title = "status"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return [
            choice
            for choice in Person.STATUS_CHOICES
            if choice[0] in (Person.SUPPORTER, Person.SUSPENDED_SUPPORTER)
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status__exact=self.value())
        return queryset


@admin.register(SupporterProxy)
class SupportersAdmin(PeopleAdmin):
    list_display = (
        "colored_status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_link",
        "region",
    )
    list_filter = (SupporterStatusListFilter, RegionListFilter)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(status__in=[Person.SUPPORTER, Person.SUSPENDED_SUPPORTER])
