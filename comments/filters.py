from dal_admin_filters import AutocompleteFilter
from django.contrib import admin
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q

from organization.models import Team
from people.filters import NONE, DistrictListFilter, RegionListFilter


class ContentTypeFilter(admin.SimpleListFilter):
    title = "typ komentovaného objektu"
    parameter_name = "content_type"

    def lookups(self, request, model_admin):
        content_types = ContentType.objects.exclude(comment=None)
        return [(c.id, c.name) for c in content_types]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(content_type=self.value())
        return queryset


class CommentAuthorFilter(AutocompleteFilter):
    title = "autor"
    field_name = "author"
    autocomplete_url = "admin:comment_author_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}


# TODO refactor this copy & paste from ApplicationRegionListFilter
class CommentRegionListFilter(RegionListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team_id__isnull=True)
            return queryset.filter(
                Q(team_id=self.value()) | Q(team__region_id=self.value())
            )
        return queryset


# TODO refactor this copy & paste from ApplicationDistrictListFilter
class CommentDistrictListFilter(DistrictListFilter):
    def queryset(self, request, queryset):
        if self.value():
            if self.value() == NONE:
                return queryset.filter(team__type=Team.Type.KS)
            # při přepínání region tu zůstane ID district z jiného kraje
            available = [str(ch[0]) for ch in self.lookups(request, None)]
            if self.value() in available:
                return queryset.filter(team_id=self.value())
        return queryset


class DatedNoteAuthorFilter(AutocompleteFilter):
    title = "autor"
    field_name = "author"
    autocomplete_url = "admin:dated_note_author_autocomplete"
    widget_attrs = {"data-html": True, "data-dropdown-css-class": "wide-drop"}
