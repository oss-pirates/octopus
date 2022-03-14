from django.contrib import admin
from django.templatetags.static import static
from django.utils.html import format_html
from simple_history.admin import SimpleHistoryAdmin

from octopus.utils import DropdownRelatedListFilter, PersonExtrasMixin
from people.search import person_search

from .filters import (
    CandidateDistrictListFilter,
    CandidateListDistrictListFilter,
    CandidateListRegionListFilter,
    CandidateRegionListFilter,
    CandidatesListAutocompleteFilter,
)
from .forms import CandidateForm, CandidatesListForm
from .models import Candidate, CandidatesList, Election


@admin.register(Election)
class ElectionAdmin(SimpleHistoryAdmin):
    actions = None
    preserve_filters = True

    list_display = ("type", "year")
    list_filter = ("type", "year")


@admin.register(CandidatesList)
class CandidatesListAdmin(SimpleHistoryAdmin):
    change_form_template = "admin/candidate_list_change_form.html"
    form = CandidatesListForm

    actions = None
    preserve_filters = True

    list_display = (
        "title",
        "election",
        "elected_num",
        "substitutes_num",
        "team_name",
    )

    list_select_related = ("election", "team__region")

    list_filter = (
        ("election", DropdownRelatedListFilter),
        "election__type",
        "election__year",
        CandidateListRegionListFilter,
        CandidateListDistrictListFilter,
    )

    search_fields = ["title"]

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name(self, obj):
        return obj.team.full_name()


@admin.register(Candidate)
class CandidateAdmin(SimpleHistoryAdmin, PersonExtrasMixin):
    form = CandidateForm

    actions = None
    preserve_filters = True

    list_display = (
        "candidates_list",
        "candidates_list_search_icon",
        "number",
        "full_name",
        "occupation",
        "residence",
    )

    list_display_links = ("number", "full_name")

    list_select_related = ("candidates_list", "candidates_list__election")

    list_filter = (
        CandidatesListAutocompleteFilter,
        ("candidates_list__election", DropdownRelatedListFilter),
        "candidates_list__election__type",
        "candidates_list__election__year",
        CandidateRegionListFilter,
        CandidateDistrictListFilter,
    )

    # to show search box
    search_fields = ["id"]

    def get_search_results(self, request, queryset, search_term):
        queryset = person_search(
            queryset, search_term, fields=["first_name", "last_name"]
        )
        return queryset, False

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        qs = super().get_queryset(request)
        qs = qs.select_related("person", "candidates_list", "candidates_list__election")
        return qs

    def get_fieldsets(self, request, obj=None):
        fieldsets = [(None, {"fields": ("candidates_list", "number")})]

        if obj:
            if obj.person:
                fieldsets += [
                    (
                        "údaje vybraného člena či RegP",
                        {
                            "fields": (
                                "person_link",
                                "first_name",
                                "last_name",
                                "degree_before_name",
                                "degree_after_name",
                                "birth_date",
                                "official_sex",
                            ),
                        },
                    ),
                    (
                        "kontakty",
                        {"fields": ("person_email", "person_phone")},
                    ),
                ]
            else:
                fieldsets += [
                    (
                        "údaje o osobě",
                        {
                            "fields": (
                                "first_name",
                                "last_name",
                                "degree_before_name",
                                "degree_after_name",
                                "birth_date",
                                "official_sex",
                            ),
                        },
                    ),
                    (
                        "kontakty",
                        {"fields": ("email", "phone")},
                    ),
                ]
        else:
            fieldsets += [
                ("vyber existujícího člena či RegP", {"fields": ("person",)}),
                (
                    "nebo zadej údaje o osobě ručně",
                    {
                        "classes": ("manual-person-data",),
                        "fields": (
                            "first_name",
                            "last_name",
                            "degree_before_name",
                            "degree_after_name",
                            "birth_date",
                            "official_sex",
                        ),
                    },
                ),
                (
                    "kontakty",
                    {"classes": ("manual-person-data",), "fields": ("email", "phone")},
                ),
            ]

        fieldsets += [
            (
                "doplňující údaje na kandidátní listinu",
                {"fields": ("occupation", "residence")},
            ),
            (
                "informace pro sestavení kandidátní listiny a volební dohled",
                {"fields": ("has_cv", "has_photo", "has_signed_declaration", "note")},
            ),
        ]

        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        fields = gconfig.get_readonly_fields(self.model)
        if obj:
            fields.add("candidates_list")
            if obj.person:
                fields |= {
                    "person_link",
                    "first_name",
                    "last_name",
                    "degree_before_name",
                    "degree_after_name",
                    "birth_date",
                    "official_sex",
                }
        return fields

    @admin.display(description="")
    def candidates_list_search_icon(self, obj):
        qs = self.request.GET.copy()
        qs["candidates_list__id__exact"] = obj.candidates_list.id
        return format_html(
            '<a href="?{}"><img src="{}"></a>',
            qs.urlencode(),
            static("admin/img/search.svg"),
        )
