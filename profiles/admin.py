from django.contrib import admin
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import PersonExtrasMixin, ReadonlyAltFieldsMixin
from people.filters import (
    PersonAutocompleteFilter,
    PersonDistrictListFilter,
    PersonRegionListFilter,
)
from people.search import related_person_search
from users.config import ModelPermissionsMixin

from .forms import ProfileForm
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(
    ModelPermissionsMixin, SimpleHistoryAdmin, PersonExtrasMixin, ReadonlyAltFieldsMixin
):
    actions = None
    preserve_filters = True
    form = ProfileForm

    list_display = ("kind", "person_link", "directory_url_link", "changed_at")

    list_filter = (
        "kind",
        PersonAutocompleteFilter,
        PersonRegionListFilter,
        PersonDistrictListFilter,
    )

    list_select_related = ("person",)

    fields = (
        "kind",
        "person",
        "directory_url_link",
        "text_short",
        "text_long",
        "photo",
        "email",
        "phone",
        "web_url",
        "facebook_url",
        "twitter_url",
        "mastodon_url",
        "instagram_url",
        "youtube_url",
        "flickr_url",
        "tiktok_url",
        "calendar_url",
        "calendar_ical_url",
        "changed_at",
    )

    readonly_fields_alts = (
        ("person", "person_link"),
        ("text_long", "text_long_html"),
    )

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = related_person_search(queryset, search_term)
        return queryset, False

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.live()
        gconfig = request.user.get_active_group_config()
        if gconfig.limit_view_by_region(self.model):
            qs = qs.filter(person__region__in=request.user.get_active_regions())
        if gconfig.limit_view_by_district(self.model):
            qs = qs.filter(person__district__in=request.user.get_active_districts())
        return qs

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj:
            fields |= {"kind", "person"}
        return fields

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        gconfig = request.user.get_active_group_config()
        restricted_fields = ["directory_url_link"] if not obj else None
        fields = gconfig.filter_fields(self.model, fields, restricted_fields)
        return self.replace_readonly_alts_in_fields(request, fields, obj)

    def delete_model(self, request, obj):
        obj.soft_delete()

    def get_team_for_restrictions(self, obj):
        return obj.person.home_team

    @admin.display(description="veřejný odkaz")
    def directory_url_link(self, obj=None):
        if obj:
            return format_html(
                '<a href="{}">{}</a>', obj.directory_url, obj.directory_url
            )
        return None
