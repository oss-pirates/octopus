from django.contrib import admin

from .models import Person, PersonEvent

MANUAL_EVENTS_AO = [
    PersonEvent.VERIFICATION_CANCELLED,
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
class PeopleAdmin(admin.ModelAdmin):
    actions = None
    preserve_filters = True
    list_display = (
        "status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_id",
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
        "status",
        "is_verified",
        "is_membership_banned",
        "is_supporter_banned",
        "people_db_id",
        "last_payment",
        "next_payment",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "status",
                    ("username", "registration_email"),
                )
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
                    "forum_id",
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
                "fields": ("note",),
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


class MemberProxy(Person):
    class Meta:
        proxy = True
        verbose_name = "člen"
        verbose_name_plural = "členové"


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
    list_display = (
        "status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_id",
        "application_exists",
    )
    list_filter = (MemberStatusListFilter, "is_verified", "application_exists")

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
        "status",
        "official_first_name",
        "official_last_name",
        "username",
        "registration_email",
        "forum_id",
    )
    list_filter = (SupporterStatusListFilter,)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.filter(status__in=[Person.SUPPORTER, Person.SUSPENDED_SUPPORTER])
