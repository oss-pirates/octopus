from urllib.parse import urlencode

from django.contrib import admin, messages
from django.db.models import Case, Count, Max, Q, When
from django.db.utils import IntegrityError
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from simple_history.admin import SimpleHistoryAdmin

from comments.utils import CommentsAdminMixin
from octopus.utils import (
    DropdownListFilter,
    DropdownRelatedListFilter,
    DropdownValuesListFilter,
    PersonExtrasMixin,
    RadioBooleanListFilter,
    ReadonlyAltFieldsMixin,
    bool_icon,
    format_green,
    format_grey,
    format_orange,
    format_red,
)
from people.models import Person
from people.search import person_search
from users.config import ModelPermissionsMixin

from .filters import (
    CandidateDistrictListFilter,
    CandidateListDistrictListFilter,
    CandidateListRegionListFilter,
    CandidateRegionListFilter,
    CandidatesListAutocompleteFilter,
    ChecksOkListFilter,
    DeclarationFileExistsListFilter,
)
from .forms import CandidateForm, CandidatesListForm, ElectionPartyForm
from .models import Candidate, CandidatesList, Election, ElectionParty

CANDIDATE_LIST_TYPE_DESCRIPTION = "Pro vytvoření „Sdružení politických stran nebo politických hnutí a nezávislých kandidátů“ v komunálních volbách vyberte „koaliční kandidátní listinu“ a jako jednu ze stran koalice „NK - Nezávislý kandidát“."
SELF_MANAGED = "Údaje si osoba spravuje sama na profil.pirati.cz"
CANDIDATES_NUM_DESCRIPTION = "V Chobotnici lze na kandidátku zadat libovolný počet kandidátů, jako rezerva, kdyby někdo odstoupil. Exportuje a podává se ale jen zákonem stanovený počet „volených míst“ případně zvýšený o „kandidáty navíc“."


def person_details(person):
    lines = [
        ("jméno", person.official_name),
        ("datum narození", person.birth_date),
        ("trvalé bydliště", person.permanent_address_in_line),
        ("email", person.first_available_email),
        ("mobil", person.phone),
        ("datová schránka", person.databox_id),
    ]
    out = []
    for name, value in lines:
        value = value or format_red("?")
        out.append(f"{name}: {value}")
    return mark_safe("<p>" + "<br>".join(out) + "</p>")


@admin.register(Election)
class ElectionAdmin(ModelPermissionsMixin, SimpleHistoryAdmin, ReadonlyAltFieldsMixin):
    actions = None
    preserve_filters = True

    list_display = (
        "type",
        "year",
        "is_actual",
        "first_round_start",
        "our_candidates_deadline",
        "candidates_deadline",
        "our_ovk_deadline",
    )
    list_filter = (("is_actual", RadioBooleanListFilter), "type", "year")

    fieldsets = [
        (None, {"fields": ("type", "year", "is_actual")}),
        (
            "hlasování",
            {
                "fields": (
                    "first_round_start",
                    "first_round_end",
                    "second_round_start",
                    "second_round_end",
                )
            },
        ),
        (
            "naše termíny",
            {
                "fields": (
                    "coalition_intention_deadline",
                    "coalition_signing_deadline",
                    "primary_elections_deadline",
                    "our_candidates_deadline",
                    "our_ovk_deadline",
                )
            },
        ),
        (
            "zákonné termíny",
            {
                "fields": (
                    "announced_date",
                    "candidates_deadline",
                    "ovk_deadline",
                    "candidate_cancel_deadline",
                )
            },
        ),
        (
            "další informace",
            {
                "fields": ("common_program_url",),
            },
        ),
    ]

    readonly_fields_alts = (("common_program_url", "common_program_url_link"),)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        restricted_fields = None
        if obj:
            if obj.type in [
                Election.Type.PARLIMENT,
                Election.Type.EUROPEAN,
                Election.Type.REGIONAL,
                Election.Type.MUNICIPAL,
            ]:
                restricted_fields = ["second_round_start", "second_round_end"]
        gconfig = request.user.get_active_group_config()
        fieldsets = self.replace_readonly_alts_in_fieldsets(request, fieldsets, obj)
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_team_for_restrictions(self, obj):
        return None


@admin.register(CandidatesList)
class CandidatesListAdmin(
    ModelPermissionsMixin,
    CommentsAdminMixin,
    SimpleHistoryAdmin,
    ReadonlyAltFieldsMixin,
):
    change_form_template = "admin/candidate_list_change_form.html"
    form = CandidatesListForm

    actions = None
    preserve_filters = True

    list_display = (
        "election",
        "location",
        "places",
        "candidates_count",
        "team_name",
        "type_short",
        "title_info",
        "official_location_info",
    )

    list_display_links = ("location",)

    list_filter = (
        ("election", DropdownRelatedListFilter),
        ("election__type", DropdownListFilter),
        ("election__year", DropdownValuesListFilter),
        "type",
        ("is_frozen", RadioBooleanListFilter),
        CandidateListRegionListFilter,
        CandidateListDistrictListFilter,
    )

    search_fields = ["location", "title", "official_location"]

    readonly_fields_alts = (
        ("program_url", "program_url_link"),
        ("contract_ratification_url", "contract_ratification_url_link"),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.annotate(_candidates_count=Count("candidate"))
        return qs.select_related("election", "team", "team__region")

    def get_fieldsets(self, request, obj=None):
        if obj:
            fieldsets = [
                (
                    None,
                    {"fields": ("election", "location", "team", "candidates_count")},
                ),
                (
                    "oficiální údaje",
                    {
                        "fields": ("title", "official_location"),
                    },
                ),
                (
                    "typ listiny a volební strany",
                    {
                        "classes": ("collapse",),
                        "fields": ("type", "parties"),
                        "description": CANDIDATE_LIST_TYPE_DESCRIPTION,
                    },
                ),
                (
                    "počty kandidátů",
                    {
                        "classes": ("collapse",),
                        "fields": (
                            "elected_num",
                            "substitutes_num",
                            "extended_head_num",
                        ),
                        "description": CANDIDATES_NUM_DESCRIPTION,
                    },
                ),
                (
                    "informace o koaliční spolupráci",
                    {
                        "fields": ("contract_file", "contract_ratification_url"),
                    },
                ),
                (
                    "obecní úřad kam se listina podává",
                    {
                        "fields": (
                            "municipality_address_name",
                            "municipality_address_street",
                            "municipality_address_city",
                            "municipality_address_zip",
                        ),
                    },
                ),
                (
                    "volební zmocněnec",
                    {
                        "fields": (
                            "agent",
                            "agent_info",
                            "agent_substitute",
                            "agent_substitute_info",
                        ),
                        "description": f"Zmocněnec i náhradník <strong>musí mít datovou schránku na fyzickou osobu</strong>. {SELF_MANAGED}",
                    },
                ),
                (
                    "další informace",
                    {
                        "fields": ("program_url",),
                    },
                ),
            ]
        else:
            fieldsets = [
                (
                    None,
                    {"fields": ("election", "location", "team")},
                ),
                (
                    "typ listiny a volební strany",
                    {
                        "fields": ("type", "parties"),
                        "description": CANDIDATE_LIST_TYPE_DESCRIPTION,
                    },
                ),
                (
                    "počty kandidátů",
                    {
                        "fields": (
                            "elected_num",
                            "substitutes_num",
                            "extended_head_num",
                        ),
                        "classes": ("manual-candidates-nums",),
                        "description": CANDIDATES_NUM_DESCRIPTION,
                    },
                ),
            ]

        restricted_fields = []
        if obj:
            if obj.election.type in [Election.Type.SENATE, Election.Type.PRESIDENT]:
                restricted_fields += ["substitutes_num", "extended_head_num"]
            if obj.election.type != Election.Type.MUNICIPAL:
                restricted_fields += ["official_location"]
            if not self.has_change_permission(request, obj):
                restricted_fields += ["agent_info", "agent_substitute_info"]
            if not obj.type == CandidatesList.Type.COALITION:
                restricted_fields += [
                    "contract_file",
                    "contract_ratification_url",
                    "contract_ratification_url_link",
                ]

        gconfig = request.user.get_active_group_config()
        fieldsets = self.replace_readonly_alts_in_fieldsets(request, fieldsets, obj)
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj:
            fields |= {"election", "team"}
            if obj.election.type in [Election.Type.SENATE, Election.Type.PRESIDENT]:
                fields |= {"elected_num", "substitutes_num"}
            if obj.type == CandidatesList.Type.SOLO:
                fields |= {"title"}
        return fields

    def get_changeform_initial_data(self, request):
        return {"parties": [ElectionParty.objects.first()]}

    def has_delete_permission(self, request, obj=None):
        if obj and obj.candidates_count > 0:
            return False
        return self.has_change_permission(request, obj)

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name(self, obj):
        return obj.team.full_name()

    @admin.display(description="míst")
    def places(self, obj):
        if obj.substitutes_num > 0:
            substitutes = format_grey(f"+ {obj.substitutes_num}")
            return mark_safe(f"{obj.elected_num} {substitutes}")
        return obj.elected_num

    @admin.display(description="kandidátů")
    def candidates_count(self, obj):
        expected = obj.elected_num + obj.substitutes_num
        value = f"{obj.candidates_count}/{expected}"
        if obj.candidates_count == 0:
            value = format_red(value)
        if obj.candidates_count >= expected:
            value = format_green(value)
        else:
            value = format_orange(value)

        link = format_html(
            '<a href="{}?candidates_list__id__exact={}">→</a>',
            reverse("admin:elections_candidate_changelist"),
            obj.id,
        )

        return mark_safe(f"{value} &nbsp; {link}")

    @admin.display(description="údaje zmocněnce")
    def agent_info(self, obj):
        return person_details(obj.agent) if obj.agent else format_red("?")

    @admin.display(description="údaje náhradníka zmocněnce")
    def agent_substitute_info(self, obj):
        return (
            person_details(obj.agent_substitute)
            if obj.agent_substitute
            else format_red("?")
        )

    @admin.display(description="název volební strany")
    def title_info(self, obj):
        return obj.title if obj.title else format_red("?")

    @admin.display(description="název volební obce")
    def official_location_info(self, obj):
        return obj.official_location if obj.official_location else format_red("?")


@admin.register(Candidate)
class CandidateAdmin(
    ModelPermissionsMixin,
    CommentsAdminMixin,
    SimpleHistoryAdmin,
    PersonExtrasMixin,
    ReadonlyAltFieldsMixin,
):
    form = CandidateForm

    actions = ["move_candidates_up", "move_candidates_down"]
    preserve_filters = True

    list_display = (
        "candidates_list",
        "candidates_list_search_icon",
        "number_short",
        "position",
        "full_name",
        "status",
        "age",
        "nominated_by_shortcut",
        "affiliation_shortcut",
        "occupation_alt",
        "residence_alt",
        "declaration_checks",
        "checks_ok",
    )

    list_display_links = ("full_name",)

    list_filter = (
        CandidatesListAutocompleteFilter,
        ("candidates_list__election", DropdownRelatedListFilter),
        ("candidates_list__election__type", DropdownListFilter),
        ("candidates_list__election__year", DropdownValuesListFilter),
        ("has_signed_declaration", RadioBooleanListFilter),
        DeclarationFileExistsListFilter,
        ("is_declaration_file_ok", RadioBooleanListFilter),
        ("we_have_declaration", RadioBooleanListFilter),
        ("is_declaration_handed_in", RadioBooleanListFilter),
        ChecksOkListFilter,
        CandidateRegionListFilter,
        CandidateDistrictListFilter,
    )

    # to show search box
    search_fields = ["id"]

    readonly_fields_alts = (
        ("occupation", "occupation_alt"),
        ("residence", "residence_alt"),
        ("birth_date", "birth_date_alt"),
        ("official_sex", "official_sex_alt"),
        ("profile_url", "profile_url_link"),
        ("decision_url", "decision_url_link"),
    )

    def get_search_results(self, request, queryset, search_term):
        queryset = person_search(
            queryset, search_term, fields=["first_name", "last_name"]
        )
        return queryset, False

    def get_queryset(self, request):
        # save request for building filtering urls
        self.request = request
        qs = super().get_queryset(request)
        qs = qs.annotate(
            checks_ok=Case(
                When(
                    Q(has_cv=True, has_photo=True, is_decision_ok=True),
                    then=True,
                ),
                default=False,
            )
        )
        qs = qs.select_related(
            "person",
            "candidates_list",
            "candidates_list__election",
            "nominated_by",
            "affiliation",
        )
        return qs

    def get_fieldsets(self, request, obj=None):
        if obj:
            fieldsets = [
                (
                    None,
                    {
                        "fields": (
                            "candidates_list",
                            "number",
                            "position",
                            "nominated_by",
                            "affiliation",
                        )
                    },
                )
            ]
            if obj.person:
                fieldsets += [
                    (
                        "údaje vybrané registrované osoby",
                        {
                            "fields": (
                                "person_link",
                                "status",
                                "first_name",
                                "last_name",
                                "degree_before_name",
                                "degree_after_name",
                                "birth_date",
                                "age",
                                "official_sex",
                                "permanent_address",
                            ),
                            "description": SELF_MANAGED,
                        },
                    ),
                    (
                        "kontakty",
                        {
                            "fields": ("person_email", "person_phone"),
                            "description": SELF_MANAGED,
                        },
                    ),
                ]
            else:
                fieldsets += [
                    (
                        "údaje o osobě",
                        {
                            "fields": (
                                "status",
                                "first_name",
                                "last_name",
                                "degree_before_name",
                                "degree_after_name",
                                "birth_date",
                                "age",
                                "official_sex",
                                "permanent_address",
                            ),
                        },
                    ),
                    (
                        "kontakty",
                        {"fields": ("email", "phone")},
                    ),
                ]

            fieldsets += [
                (
                    "doplňující údaje na kandidátní listinu",
                    {"fields": ("occupation", "residence")},
                ),
                (
                    "prohlášení kandidáta",
                    {
                        "fields": (
                            "declaration_pdf_link",
                            "has_signed_declaration",
                            "declaration_file",
                            "is_declaration_file_ok",
                            "we_have_declaration",
                            "is_declaration_handed_in",
                            "extra_file",
                        )
                    },
                ),
                (
                    "informace o sestavení kandidátní listiny",
                    {"fields": ("decision_url", "profile_url")},
                ),
                (
                    "volební dohled RV",
                    {"fields": ("is_decision_ok", "has_cv", "has_photo")},
                ),
            ]

        else:
            fieldsets = [
                (
                    None,
                    {
                        "fields": (
                            "candidates_list",
                            "number",
                            "nominated_by",
                            "affiliation",
                        )
                    },
                ),
                (
                    "vyber registrovanou osobu",
                    {
                        "fields": ("person",),
                        "description": Person.status_marks_info(),
                    },
                ),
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
                            "permanent_address",
                        ),
                    },
                ),
                (
                    "kontakty",
                    {
                        "classes": ("manual-person-data",),
                        "fields": ("email", "phone"),
                    },
                ),
                (
                    "doplňující údaje na kandidátní listinu",
                    {"fields": ("occupation", "residence")},
                ),
                (
                    "informace o sestavení kandidátní listiny",
                    {"fields": ("decision_url", "profile_url")},
                ),
            ]

        gconfig = request.user.get_active_group_config()
        restricted_fields = None
        if obj and not self.has_change_permission(request, obj):
            restricted_fields = [
                "permanent_address",
                "declaration_pdf_link",
                "declaration_file",
            ]
        fieldsets = self.replace_readonly_alts_in_fieldsets(request, fieldsets, obj)
        return gconfig.filter_fieldsets(self.model, fieldsets, restricted_fields)

    def get_readonly_fields(self, request, obj=None):
        fields = super().get_readonly_fields(request, obj)
        if obj:
            if obj.person:
                fields |= {
                    "person_link",
                    "first_name",
                    "last_name",
                    "degree_before_name",
                    "degree_after_name",
                    "birth_date",
                    "official_sex",
                    "permanent_address",
                }
            if not obj.declaration_file:
                fields |= {"is_declaration_file_ok"}
            if obj.is_declaration_file_ok:
                fields |= {"declaration_file"}
        return fields

    def get_team_for_restrictions(self, obj):
        return obj.candidates_list.team

    def has_delete_permission(self, request, obj=None):
        can_delete = self.has_change_permission(request, obj)
        if can_delete:
            gconfig = request.user.get_active_group_config()
            # TODO hardcoded hack, refactor!
            if gconfig.name == "Člen RV":
                return False
        return can_delete

    def _another_redirect(self, obj):
        max_number = (
            obj.candidates_list.candidate_set.all()
            .aggregate(Max("number"))
            .get("number__max")
        )
        number = max_number + 1
        url = reverse("admin:elections_candidate_add")
        params = {"candidates_list": obj.candidates_list_id, "number": number}
        return redirect(f"{url}?{urlencode(params)}")

    def response_add(self, request, obj, post_url_continue=None):
        response = super().response_add(request, obj, post_url_continue)
        if "_addanother" in request.POST:
            return self._another_redirect(obj)
        return response

    def response_change(self, request, obj):
        response = super().response_change(request, obj)
        if "_addanother" in request.POST:
            return self._another_redirect(obj)
        return response

    @admin.action(permissions=["change"], description="posunout kandidáty nahoru")
    def move_candidates_up(self, request, queryset):
        candidates = queryset.order_by("number")

        for candidate in candidates:
            if not self.has_change_permission(request, candidate):
                self.message_user(
                    request,
                    f"Nemáte oprávnění upravovat kandidáta {candidate}.",
                    level=messages.WARNING,
                )
                return

            if candidate.number == 1:
                self.message_user(
                    request,
                    f"Kandidáta {candidate} nelze posunout nahoru.",
                    level=messages.WARNING,
                )
                return

        for candidate in candidates:
            candidate.number -= 1
            try:
                candidate.save()
                self.message_user(request, f"Kandidát {candidate} byl posunut nahoru.")
            except IntegrityError:
                self.message_user(
                    request,
                    f"Kandidáta {candidate} nelze posunout nahoru, místo je obsazeno.",
                    level=messages.WARNING,
                )
                return

    @admin.action(permissions=["change"], description="posunout kandidáty dolů")
    def move_candidates_down(self, request, queryset):
        candidates = queryset.order_by("-number")

        for candidate in candidates:
            if not self.has_change_permission(request, candidate):
                self.message_user(
                    request,
                    f"Nemáte oprávnění upravovat kandidáta {candidate}",
                    level=messages.WARNING,
                )
                return

        for candidate in candidates:
            candidate.number += 1
            try:
                candidate.save()
                self.message_user(request, f"Kandidát {candidate} byl posunut dolů.")
            except IntegrityError:
                self.message_user(
                    request,
                    f"Kandidáta {candidate} nelze posunout dolů, místo je obsazeno.",
                    level=messages.WARNING,
                )
                return

    def get_actions(self, request):
        actions = super().get_actions(request)

        if "delete_selected" in actions:
            del actions["delete_selected"]

        gconfig = request.user.get_active_group_config()
        if "number" not in gconfig.get_editable_fields(self.model):
            if "move_candidates_up" in actions:
                del actions["move_candidates_up"]
            if "move_candidates_down" in actions:
                del actions["move_candidates_down"]

        return actions

    @admin.display(description="")
    def candidates_list_search_icon(self, obj):
        qs = self.request.GET.copy()
        qs["candidates_list__id__exact"] = obj.candidates_list.id
        return format_html(
            '<a href="?{}"><img src="{}"></a>',
            qs.urlencode(),
            static("admin/img/search.svg"),
        )

    @admin.display(description="navrhucící strana")
    def nominated_by_shortcut(self, obj):
        return obj.nominated_by.shortcut

    @admin.display(description="politická příslušnost")
    def affiliation_shortcut(self, obj):
        return obj.affiliation.shortcut

    @admin.display(description="dohled", boolean=True)
    def checks_ok(self, obj):
        return obj.checks_ok

    @admin.display(description="č.", ordering="number")
    def number_short(self, obj):
        return obj.number

    @admin.display(description="PDF pro tisk")
    def declaration_pdf_link(self, obj):
        if obj.candidates_list.election.type == Election.Type.MUNICIPAL:
            if obj.can_print_declaration(self.request.user):
                address_info = ""
                if not obj.permanent_address:
                    address_info = "Doporučujeme doplnit trvalou adresu kandidáta, nebo ji bude třeba na prohlášení vyplnit ručně."

                missing = obj.missing_info_for_declaration()
                if missing:
                    text = format_orange(
                        mark_safe(
                            '<p><img src="/static/admin/img/icon-alert.svg"> Pro možnost tisku prohlášení doplňte:<br> - '
                            + "<br>- ".join(missing)
                            + "</p>"
                        )
                    )
                    if address_info:
                        return mark_safe(
                            f'<p><img src="/static/admin/img/icon-alert.svg"> {address_info}</p>{text}'
                        )
                    return text

                link = format_html(
                    '<a href="{}">{}</a>',
                    reverse("admin:candidate_declaration_pdf", args=(obj.id,)),
                    obj.get_declaration_pdf_filename(),
                )
                return (
                    mark_safe(
                        f'<p><img src="/static/admin/img/icon-alert.svg"> {address_info}</p><p>{link}</p>'
                    )
                    if address_info
                    else link
                )
        return "-"

    @admin.display(
        description=mark_safe(
            '<abbr title="(podepsáno) (nahráto) (v pořádku) (máme originál) (odevzdáno na úřad)">prohlášení</abbr>'
        )
    )
    def declaration_checks(self, obj):
        if obj:
            icons = [
                bool_icon(obj.has_signed_declaration, "podepsáno"),
                bool_icon(bool(obj.declaration_file), "nahráto"),
                bool_icon(obj.is_declaration_file_ok, "v pořádku"),
                bool_icon(obj.we_have_declaration, "máme originál"),
                bool_icon(obj.is_declaration_handed_in, "odevzdáno na úřad"),
            ]
            return mark_safe("".join(icons))
        return "-"


@admin.register(ElectionParty)
class ElectionPartyAdmin(
    ModelPermissionsMixin, admin.ModelAdmin, ReadonlyAltFieldsMixin
):
    actions = None
    preserve_filters = True
    form = ElectionPartyForm

    list_display = ("shortcut", "name", "is_terminated_alt", "is_blocked_alt")
    list_filter = ("is_terminated", "is_blocked")

    fields = (
        "shortcut",
        "name",
        "is_terminated",
        "is_blocked",
    )

    search_fields = ("name", "shortcut")

    readonly_fields_alts = (
        ("is_terminated", "is_terminated_alt"),
        ("is_blocked", "is_blocked_alt"),
    )

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        gconfig = request.user.get_active_group_config()
        fields = gconfig.filter_fields(self.model, fields)
        return self.replace_readonly_alts_in_fields(request, fields, obj)

    def get_team_for_restrictions(self, obj):
        return None
