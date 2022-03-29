from django.conf import settings
from django.contrib import admin
from django.db.models import Q
from django.templatetags.static import static
from django.utils.html import format_html
from django.utils.safestring import mark_safe


class Color:
    GREEN = "009900"
    ORANGE = "EE8800"
    GREY = "888888"
    DARK_GREY = "333333"
    BLUE = "0000FF"
    PURPLE = "FF0088"
    RED = "AA0000"


def running_in_test_env():
    return settings.OCTOPUS_ENV in ["dev", "test"]


class PersonExtrasMixin:
    @admin.display(description="osoba")
    def person_link(self, obj):
        if obj.person:
            return obj.person.change_link()
        return "-"

    @admin.display(description="")
    def person_search_icon(self, obj):
        if obj.person:
            qs = self.request.GET.copy()
            qs["person__id__exact"] = obj.person.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""


class TeamExtrasMixin:
    @admin.display(description="tým", ordering="team")
    def team_link(self, obj):
        if obj.team:
            return obj.team.change_link()
        return "-"

    @admin.display(description="")
    def team_search_icon(self, obj):
        if obj.team:
            qs = self.request.GET.copy()
            qs["team__id__exact"] = obj.team.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""


class GroupExtrasMixin:
    @admin.display(description="skupina", ordering="group")
    def group_link(self, obj):
        if obj.group:
            return obj.group.change_link()
        return "-"

    @admin.display(description="")
    def group_search_icon(self, obj):
        if obj.group:
            qs = self.request.GET.copy()
            qs["group__id__exact"] = obj.group.id
            return format_html(
                '<a href="?{}"><img src="{}"></a>',
                qs.urlencode(),
                static("admin/img/search.svg"),
            )
        return ""


class ColoredStatusMixin:
    @admin.display(description="status", ordering="status")
    def colored_status(self):
        return format_html(
            '<span style="color: #{};">{}</span>',
            self.STATUS_COLORS[self.status],
            self.get_status_display(),
        )


def bool_icon(value):
    if value is True:
        file = static("admin/img/icon-yes.svg")
    else:
        file = static("admin/img/icon-no.svg")
    return mark_safe(f'<img src="{file}" alt="{bool(value)}">')


def bool_icon_alt(value):
    if value is True:
        file = static("admin/img/icon-yes-orange.svg")
    else:
        file = static("admin/img/icon-no-grey.svg")
    return mark_safe(f'<img src="{file}" alt="{bool(value)}">')


class RelatedPrefixFieldLookupMixin:
    related_prefix = None

    def field_lookup(self, name, value):
        if self.related_prefix:
            name = f"{self.related_prefix}__{name}"
        return Q(**{name: value})


class DropdownListFilter(admin.ChoicesFieldListFilter):
    template = "admin_interface/dropdown_filter.html"


class DropdownRelatedListFilter(admin.RelatedFieldListFilter):
    template = "admin_interface/dropdown_filter.html"


class DropdownValuesListFilter(admin.AllValuesFieldListFilter):
    template = "admin_interface/dropdown_filter.html"


class RadioListFilter(admin.SimpleListFilter):
    template = "admin/radio_filter.html"


class RadioBooleanListFilter(admin.BooleanFieldListFilter):
    template = "admin/radio_filter.html"


class RadioChoicesListFilter(admin.ChoicesFieldListFilter):
    template = "admin/radio_filter.html"
