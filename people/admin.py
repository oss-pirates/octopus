from django.conf import settings
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin

from applications.models import Verification

from .filters import (
    DistrictListFilter,
    MemberStatusListFilter,
    RegionListFilter,
    SupporterStatusListFilter,
)
from .forms import HistoryPersonForm, MemberProxyForm, SupporterProxyForm
from .inlines import PersonEventInline
from .models import MemberProxy, Person, PersonEvent, SupporterProxy

STATUS_COLORS = {
    Person.PERSON: "333333",
    Person.SUPPORTER: "0000AA",
    Person.MEMBER: "008800",
    Person.SUSPENDED_MEMBER: "EE8800",
    Person.SUSPENDED_SUPPORTER: "FF0088",
    Person.DEAD: "888888",
}


@admin.register(Person)
class PeopleAdmin(SimpleHistoryAdmin):
    change_form_template = "admin/person_change_form.html"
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

    list_filter = ("status", "is_verified", "has_nda", "can_be_contacted")

    search_fields = (
        "official_first_name",
        "official_last_name",
        "display_first_name",
        "display_last_name",
        "registration_email",
        "username",
    )

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "colored_status",
                    "team_info",
                    "username",
                    "registration_email",
                    "registration_email_link",
                    "is_verified",
                    "has_nda",
                    "can_be_contacted",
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
                )
            },
        ),
        (
            "osobní údaje",
            {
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
                    "contact_address_name",
                    "contact_address_street",
                    "contact_address_city",
                    "contact_address_zip",
                    "contact_address_visibility",
                ),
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
                    "people_db_id",
                ),
            },
        ),
        (
            "členství",
            {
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
                "fields": (
                    "note",
                    "history_change_reason",
                ),
            },
        ),
    )

    radio_fields = {"application_exists": admin.HORIZONTAL}

    inlines = (PersonEventInline,)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        config = request.user.get_active_group_config()
        if config.limit_by_region:
            qs = qs.filter(region__in=config.get_user_regions(request.user))
        if config.limit_by_district:
            qs = qs.filter(district__in=config.get_user_districts(request.user))
        return qs

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        config = request.user.get_active_group_config()
        return config.filter_fieldsets(self.model, fieldsets)

    def get_readonly_fields(self, request, obj=None):
        config = request.user.get_active_group_config()
        return config.get_readonly_fields(self.model)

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

    def response_change(self, request, obj):
        if "_create_verification" in request.POST:
            Verification.create(obj, request.user, "vytvořena v Chobotnici")
            self.message_user(request, f"Žádost o ověření osoby {obj} byla vytvořena.")
            return HttpResponseRedirect(
                reverse("admin:applications_verification_changelist")
            )
        return super().response_change(request, obj)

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
                '<a href="{}{}" target="_blank">{}</a>',
                settings.FORUM_PROFILE_URL,
                obj.forum_id,
                obj.forum_id,
            )
        return "-"

    forum_link.short_description = "ID ve fóru"
    forum_link.admin_order_field = "forum_id"

    def team_info(self, obj):
        links = []
        params = []
        if obj.region:
            links.append('<a href="{}">{}</a>')
            params.append(
                reverse("admin:organization_team_change", args=(obj.region.id,))
            )
            params.append(obj.region.name)
        if obj.district:
            links.append('<a href="{}">{}</a>')
            params.append(
                reverse("admin:organization_team_change", args=(obj.district.id,))
            )
            params.append(obj.district.name)
        return format_html(" — ".join(links), *params)

    team_info.short_description = "sdružení"

    def registration_email_link(self, obj):
        return format_html(
            '<a href="mailto:{}" target="_blank">{}</a>',
            obj.registration_email,
            obj.registration_email,
        )

    registration_email_link.short_description = "Registrační email"

    def contact_email_link(self, obj):
        if obj.contact_email:
            return format_html(
                '<a href="mailto:{}" target="_blank">{}</a>',
                obj.contact_email,
                obj.contact_email,
            )
        return "-"

    contact_email_link.short_description = "Kontaktní email"

    def keycloak_id_link(self, obj):
        if obj.keycloak_id:
            return format_html(
                '<a href="{}{}" target="_blank">{}</a>',
                settings.KEYCLOAK_PROFILE_URL,
                obj.keycloak_id,
                obj.keycloak_id,
            )
        return "-"

    keycloak_id_link.short_description = "Keycloak ID"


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
        RegionListFilter,
        DistrictListFilter,
        "is_verified",
        "has_nda",
        "application_exists",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.select_related("region", "district")
        return qs.filter(status__in=[Person.MEMBER, Person.SUSPENDED_MEMBER])


@admin.register(SupporterProxy)
class SupportersAdmin(PeopleAdmin):
    form = SupporterProxyForm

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
        SupporterStatusListFilter,
        RegionListFilter,
        DistrictListFilter,
        "has_nda",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.select_related("region", "district")
        return qs.filter(status__in=[Person.SUPPORTER, Person.SUSPENDED_SUPPORTER])
