import re
from functools import partial

from django import forms
from django.contrib import admin
from django.contrib.postgres.lookups import Unaccent
from django.db.models import Count, Q
from django.http import JsonResponse
from django.template import defaultfilters
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.utils.timezone import get_current_timezone
from markdownx.widgets import AdminMarkdownxWidget
from simple_history.models import HistoricalRecords


class Color:
    GREEN = "009900"
    ORANGE = "EE8800"
    GREY = "888888"
    DARK_GREY = "333333"
    BLUE = "0000FF"
    PURPLE = "FF0088"
    RED = "AA0000"


def format_color(color, value):
    return format_html('<span style="color: #{};">{}</span>', color, value)


format_red = partial(format_color, Color.RED)
format_orange = partial(format_color, Color.ORANGE)
format_green = partial(format_color, Color.GREEN)
format_grey = partial(format_color, Color.GREY)


def change_url(obj, meta=None):
    if meta:
        return reverse(
            f"admin:{meta.app_label}_{meta.model_name}_change", args=(obj.id,)
        )
    return reverse(
        f"admin:{obj._meta.app_label}_{obj._meta.model_name}_change", args=(obj.id,)
    )


def get_verbose_name(model, field_name):
    return model._meta.get_field(field_name).verbose_name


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


def bool_icon(value, title=None):
    if value is True:
        file = static("admin/img/icon-yes.svg")
    else:
        file = static("admin/img/icon-no.svg")
    if title:
        return mark_safe(f'<img src="{file}" alt="{bool(value)}" title="{title}">')
    return mark_safe(f'<img src="{file}" alt="{bool(value)}">')


def bool_icon_alt(value, title=None):
    if value is True:
        file = static("admin/img/icon-yes-orange.svg")
    else:
        file = static("admin/img/icon-no-grey.svg")
    if title:
        return mark_safe(f'<img src="{file}" alt="{bool(value)}" title="{title}">')
    return mark_safe(f'<img src="{file}" alt="{bool(value)}">')


def bool_icon_optional(value, title=None):
    if value is True:
        file = static("admin/img/icon-yes.svg")
    else:
        file = static("admin/img/icon-no-grey.svg")
    if title:
        return mark_safe(f'<img src="{file}" alt="{bool(value)}" title="{title}">')
    return mark_safe(f'<img src="{file}" alt="{bool(value)}">')


def bool_icon_dimmed(value, title=None):
    if value is True:
        file = static("admin/img/icon-yes-grey.svg")
    else:
        file = static("admin/img/icon-no.svg")
    if title:
        return mark_safe(f'<img src="{file}" alt="{bool(value)}" title="{title}">')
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


class ReadonlyAltFieldsMixin:
    """
    Mixin for replacing readonly fields with alternate fields.

    Expects that collection `readonly_fields_alts = ((old_field, new_field), ...)`
    is set on ModelAdmin.
    """

    def _get_readonly_fields_alts(self, request, obj):
        readonly = self.get_readonly_fields(request, obj)
        return [item for item in self.readonly_fields_alts if item[0] in readonly]

    def _non_mutable_fields_replace(self, fields, alts):
        fields_copy = None
        for old_field, new_field in alts:
            if old_field in fields:
                if not fields_copy:
                    fields_copy = list(fields)
                fields_copy[fields_copy.index(old_field)] = new_field
        return fields_copy or fields

    def replace_readonly_alts_in_fields(self, request, fields, obj):
        alts = self._get_readonly_fields_alts(request, obj)
        if not alts:
            return fields
        return self._non_mutable_fields_replace(fields, alts)

    def replace_readonly_alts_in_fieldsets(self, request, fieldsets, obj):
        alts = self._get_readonly_fields_alts(request, obj)
        if not alts:
            return fieldsets
        out = []
        for name, fset in fieldsets:
            fields = self._non_mutable_fields_replace(fset["fields"], alts)
            field_options = fset.copy()
            field_options["fields"] = fields
            out.append((name, field_options))
        return out


class OctopusAdminMarkdownxWidget(AdminMarkdownxWidget):
    template_name = "markdownx/admin_widget.html"


class ToastUiWidget(forms.Widget):
    template_name = "shared/toast_ui_widget.html"

    @staticmethod
    def clean_content(value):
        value = re.sub(r"\!\[.+\]\(data:image.+\)", "", value)
        # https://github.com/nhn/tui.editor/issues/2813
        return re.sub(r"\\([,\.])", r"\1", value)


class AutocompleteCheckMixin:
    def get(self, request, *args, **kwargs):
        if "check_value" in request.GET:
            value = request.GET.get("check_value")
            if value:
                if hasattr(self, "get_queryset"):
                    if self.get_queryset().filter(id=value).exists():
                        return JsonResponse({"available": True})

                if hasattr(self, "get_list"):
                    if "check_text" in request.GET:
                        text = request.GET.get("check_text")
                        if (value, text) in self.get_list():
                            return JsonResponse({"available": True})
                    else:
                        if value in (k for k, v in self.get_list()):
                            return JsonResponse({"available": True})

            return JsonResponse({"available": False})
        return super().get(request, *args, **kwargs)


class DefaultYesRadioListFilter(RadioListFilter):
    def lookups(self, request, model_admin):
        return (
            ("all", "vše"),
            (None, "ano"),
            ("no", "ne"),
        )

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            if lookup is None:
                yield {
                    "selected": self.value() is None,
                    "query_string": changelist.get_query_string(
                        remove=[self.parameter_name]
                    ),
                    "display": "ano",
                }
            else:
                yield {
                    "selected": self.value() == str(lookup),
                    "query_string": changelist.get_query_string(
                        {self.parameter_name: lookup}
                    ),
                    "display": title,
                }


class DefaultNoRadioListFilter(RadioListFilter):
    def lookups(self, request, model_admin):
        return (
            ("all", "vše"),
            ("yes", "ano"),
            (None, "ne"),
        )

    def choices(self, changelist):
        for lookup, title in self.lookup_choices:
            if lookup is None:
                yield {
                    "selected": self.value() is None,
                    "query_string": changelist.get_query_string(
                        remove=[self.parameter_name]
                    ),
                    "display": "ne",
                }
            else:
                yield {
                    "selected": self.value() == str(lookup),
                    "query_string": changelist.get_query_string(
                        {self.parameter_name: lookup}
                    ),
                    "display": title,
                }


class TagListFilter(admin.SimpleListFilter):
    template = "admin_interface/dropdown_filter.html"
    count_filter = None

    def get_tags(self):
        if self.count_filter:
            cnt = Count("person", filter=self.count_filter)
        else:
            cnt = Count("person")
        return self.model.objects.all().annotate(count=cnt).order_by(Unaccent("name"))

    def lookups(self, request, model_admin):
        return [(t.slug, t.name) for t in self.get_tags()]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(
                **{f"{self.parameter_name}s__slug__exact": self.value()}
            )
        return queryset


class ProxyAwareHistoricalRecords(HistoricalRecords):
    """
    Úprava pro použítí v proxy modelech.

    https://github.com/jazzband/django-simple-history/issues/544#issuecomment-590687675
    """

    def get_meta_options(self, model, *args, **kwargs):
        meta_options = super().get_meta_options(model, *args, **kwargs)
        if model._meta.proxy:
            meta_options["managed"] = False
        return meta_options


def render_datetime(value, format="DATETIME_FORMAT"):
    return defaultfilters.date(value.astimezone(get_current_timezone()), format)
