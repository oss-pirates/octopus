import functools
from urllib.parse import urlencode

from django.contrib import admin, messages
from django.db.models import Count, Max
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
    bool_icon_optional,
    format_green,
    format_grey,
    format_orange,
    format_red,
)
from people.models import Person
from people.search import person_search
from users.config import GROUP_NAME_KK, GROUP_NAME_RV, ModelPermissionsMixin

from .config import INDEPENDENT_PARTY_SHORTCUT, NO_PARTY_AFFILIATION_SHORTCUT
from .filters import (
    CandidateDistrictListFilter,
    CandidateListDistrictListFilter,
    CandidateListRegionListFilter,
    CandidateRegionListFilter,
    CandidatesListAutocompleteFilter,
    DeclarationFileExistsListFilter,
)
from .forms import CandidateForm, CandidatesListForm, ElectionPartyForm
from .inlines import CandidatesListPartyInline
from .models import Candidate, CandidatesList, Election, ElectionParty

CANDIDATE_LIST_TYPE_DESCRIPTION = "Pro vytvoření „Sdružení politických stran nebo politických hnutí a nezávislých kandidátů“ v komunálních volbách vyberte „koaliční kandidátní listinu“ a jako jednu ze stran koalice „NK - Nezávislý kandidát“."
SELF_MANAGED = "Údaje si osoba spravuje sama na profil.pirati.cz"
CANDIDATES_NUM_DESCRIPTION = "V Chobotnici lze na kandidátku zadat libovolný počet kandidátů, jako rezerva, kdyby někdo odstoupil. Exportuje a podává se ale jen zákonem stanovený počet „volených míst“ případně zvýšený o „kandidáty navíc“."


def person_details(person):
    lines = [
        ("jméno", person.official_name),
        ("trvalý pobyt", person.permanent_address_in_line),
        ("email", person.first_available_email),
        ("mobil", person.phone),
    ]
    out = []
    for name, value in lines:
        value = value or bool_icon(False)
        out.append(f"{name}: {value}")
    out.append(f"datová schránka: {person.databox_id or ''}")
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
        (None, {"fields": ("type", "year", "is_actual", "is_declaration_ready")}),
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
        "is_handed_in",
    )

    list_display_links = ("location",)

    list_filter = (
        ("election", DropdownRelatedListFilter),
        ("election__type", DropdownListFilter),
        ("election__year", DropdownValuesListFilter),
        "type",
        ("parties", DropdownRelatedListFilter),
        ("is_handed_in", RadioBooleanListFilter),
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
                    "další informace",
                    {
                        "fields": ("program_url",),
                    },
                ),
                (
                    "úřad kam se listina podává",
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
                        "description": "vyber registrovanou osobu nebo zadej údaje o zmocněnci ručně",
                        "fields": (
                            "agent",
                            "agent_info",
                            "agent_first_name",
                            "agent_last_name",
                            "agent_address",
                            "agent_email",
                            "agent_phone",
                            "agent_databox_id",
                        ),
                    },
                ),
                (
                    "náhradník volebního zmocněnce",
                    {
                        "description": "vyber registrovanou osobu nebo zadej údaje o náhradníkovi zmocněnce ručně",
                        "fields": (
                            "agent_substitute",
                            "agent_substitute_info",
                            "agent_substitute_first_name",
                            "agent_substitute_last_name",
                            "agent_substitute_address",
                            "agent_substitute_email",
                            "agent_substitute_phone",
                            "agent_substitute_databox_id",
                        ),
                    },
                ),
                (
                    "podání kandidátky",
                    {
                        "fields": (
                            "is_handed_in",
                            "municipality_verification_file",
                        ),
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
            if not obj.agent:
                restricted_fields += ["agent_info"]
            if not obj.agent_substitute:
                restricted_fields += ["agent_substitute_info"]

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
            if obj.election.type in [Election.Type.EUROPEAN, Election.Type.PRESIDENT]:
                fields |= {"location"}
        return fields

    def get_changeform_initial_data(self, request):
        return {"parties": [ElectionParty.objects.first()]}

    def has_delete_permission(self, request, obj=None):
        if obj and obj.candidates_count > 0:
            return False
        return self.has_change_permission(request, obj)

    def get_inlines(self, request, obj=None):
        inlines = super().get_inlines(request, obj)
        if obj:
            return [CandidatesListPartyInline] + inlines
        return inlines

    def get_team_for_comment(self, obj):
        return obj.team

    @admin.display(description="oblastní sdružení", ordering="team")
    def team_name(self, obj):
        if obj.team:
            return obj.team.full_name()
        return ""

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
        return person_details(obj.agent) if obj.agent else bool_icon(False)

    @admin.display(description="údaje náhradníka zmocněnce")
    def agent_substitute_info(self, obj):
        return (
            person_details(obj.agent_substitute)
            if obj.agent_substitute
            else bool_icon(False)
        )

    @admin.display(description="název volební strany")
    def title_info(self, obj):
        return obj.title if obj.title else bool_icon(False)

    @admin.display(description="název volební obce")
    def official_location_info(self, obj):
        if obj.election.type == Election.Type.MUNICIPAL:
            return obj.official_location if obj.official_location else bool_icon(False)
        return ""


@admin.register(Candidate)
class CandidateAdmin(
    ModelPermissionsMixin,
    CommentsAdminMixin,
    SimpleHistoryAdmin,
    PersonExtrasMixin,
    ReadonlyAltFieldsMixin,
):
    form = CandidateForm

    actions = [
        "move_candidates_up",
        "move_candidates_down",
        "check_has_signed_declaration",
        "uncheck_has_signed_declaration",
        "check_we_have_declaration",
        "uncheck_we_have_declaration",
        "check_is_declaration_handed_in",
        "uncheck_is_declaration_handed_in",
        "check_is_decision_ok",
        "uncheck_is_decision_ok",
    ]

    preserve_filters = True

    list_display = (
        "candidates_list_link",
        "candidates_list_search_icon",
        "number_short",
        "position",
        "full_name",
        "status",
        "age",
        "has_official_sex",
        "nominated_by_shortcut",
        "affiliation_shortcut",
        "occupation_alt",
        "residence_alt",
        "declaration_checks",
        "conditions_checks",
    )

    list_display_links = ("full_name",)

    list_filter = (
        CandidatesListAutocompleteFilter,
        ("candidates_list__election", DropdownRelatedListFilter),
        ("candidates_list__election__type", DropdownListFilter),
        ("candidates_list__election__year", DropdownValuesListFilter),
        ("nominated_by", DropdownRelatedListFilter),
        ("has_signed_declaration", RadioBooleanListFilter),
        DeclarationFileExistsListFilter,
        ("is_declaration_file_ok", RadioBooleanListFilter),
        ("we_have_declaration", RadioBooleanListFilter),
        ("meets_the_conditions", RadioBooleanListFilter),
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
        ("has_cv", "has_cv_icon"),
        ("has_photo", "has_photo_icon"),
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
            ]

            if obj.is_nominated_by_pirates:
                fieldsets += [
                    (
                        "volební dohled RV",
                        {
                            "fields": (
                                "conditions_info",
                                "is_member_or_supporter_icon",
                                "is_decision_ok",
                                "has_cv",
                                "has_photo",
                                "meets_the_conditions",
                            )
                        },
                    )
                ]
            else:
                fieldsets += [
                    (
                        "volební dohled RV",
                        {"fields": ("conditions_info",)},
                    )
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
        if obj and not (
            self.has_change_permission(request, obj) or gconfig.name == GROUP_NAME_KK
        ):
            restricted_fields = [
                "official_sex_alt",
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
                fields |= {"is_declaration_file_ok", "meets_the_conditions"}
            if obj.is_declaration_file_ok:
                fields |= {"declaration_file"}
            if obj.must_be_member_or_supporter and not obj.is_member_or_supporter:
                fields |= {"meets_the_conditions"}
        return fields

    def get_team_for_comment(self, obj):
        return obj.candidates_list.team

    def get_team_for_restrictions(self, obj):
        return obj.candidates_list.team

    def has_delete_permission(self, request, obj=None):
        can_delete = self.has_change_permission(request, obj)
        if can_delete:
            gconfig = request.user.get_active_group_config()
            # TODO hardcoded hack, refactor!
            if gconfig.name == GROUP_NAME_RV:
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

    def actions_precheck(func):
        @functools.wraps(func)
        def wrapper(self, request, queryset):
            if len(set(queryset.values_list("candidates_list_id", flat=True))) > 1:
                self.message_user(
                    request,
                    "Hromadné akce nelze provádět nad kandidáty z různých kandidátních listin.",
                    level=messages.WARNING,
                )
                return

            for candidate in queryset:
                if not self.has_change_permission(request, candidate):
                    self.message_user(
                        request,
                        f"Nemáte oprávnění upravovat kandidáta {candidate}",
                        level=messages.WARNING,
                    )
                    return

            return func(self, request, queryset)

        return wrapper

    @admin.action(permissions=["change"], description="posunout kandidáty nahoru")
    @actions_precheck
    def move_candidates_up(self, request, queryset):
        candidates = queryset.order_by("number")

        for candidate in candidates:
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
    @actions_precheck
    def move_candidates_down(self, request, queryset):
        candidates = queryset.order_by("-number")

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

    @admin.action(permissions=["change"], description="označit - prohlášení podepsáno")
    @actions_precheck
    def check_has_signed_declaration(self, request, queryset):
        for candidate in queryset:
            candidate.has_signed_declaration = True
            candidate.save()
            self.message_user(
                request, f"Kandidát {candidate} byl označen: „prohlášení podepsáno“."
            )

    @admin.action(permissions=["change"], description="zrušit - prohlášení podepsáno")
    @actions_precheck
    def uncheck_has_signed_declaration(self, request, queryset):
        for candidate in queryset:
            candidate.has_signed_declaration = False
            candidate.save()
            self.message_user(
                request,
                f"Kandidátovi {candidate} bylo zrušeno označení: „prohlášení podepsáno“.",
            )

    @admin.action(
        permissions=["change"], description="označit - máme originál prohlášení"
    )
    @actions_precheck
    def check_we_have_declaration(self, request, queryset):
        for candidate in queryset:
            candidate.we_have_declaration = True
            candidate.save()
            self.message_user(
                request,
                f"Kandidát {candidate} byl označen: „máme originál prohlášení“.",
            )

    @admin.action(
        permissions=["change"], description="zrušit - máme originál prohlášení"
    )
    @actions_precheck
    def uncheck_we_have_declaration(self, request, queryset):
        for candidate in queryset:
            candidate.we_have_declaration = False
            candidate.save()
            self.message_user(
                request,
                f"Kandidátovi {candidate} bylo zrušeno označení: „máme originál prohlášení“.",
            )

    @admin.action(
        permissions=["change"], description="označit - prohlášení odevzdáno na úřad"
    )
    @actions_precheck
    def check_is_declaration_handed_in(self, request, queryset):
        for candidate in queryset:
            candidate.is_declaration_handed_in = True
            candidate.save()
            self.message_user(
                request,
                f"Kandidát {candidate} byl označen: „prohlášení odevzdáno na úřad“.",
            )

    @admin.action(
        permissions=["change"], description="zrušit - prohlášení odevzdáno na úřad"
    )
    @actions_precheck
    def uncheck_is_declaration_handed_in(self, request, queryset):
        for candidate in queryset:
            candidate.is_declaration_handed_in = False
            candidate.save()
            self.message_user(
                request,
                f"Kandidátovi {candidate} bylo zrušeno označení: „prohlášení odevzdáno na úřad“.",
            )

    @admin.action(permissions=["change"], description="označit - primárky/doplnění")
    @actions_precheck
    def check_is_decision_ok(self, request, queryset):
        for candidate in queryset:
            if candidate.is_nominated_by_pirates:
                candidate.is_decision_ok = True
                candidate.save()
                self.message_user(
                    request,
                    f"Kandidát {candidate} byl označen: „primárky/doplnění“.",
                )

    @admin.action(permissions=["change"], description="zrušit - primárky/doplnění")
    @actions_precheck
    def uncheck_is_decision_ok(self, request, queryset):
        for candidate in queryset:
            if candidate.is_nominated_by_pirates:
                candidate.is_decision_ok = False
                candidate.save()
                self.message_user(
                    request,
                    f"Kandidátovi {candidate} bylo zrušeno označení: „primárky/doplnění“.",
                )

    def get_actions(self, request):
        actions = super().get_actions(request)
        gconfig = request.user.get_active_group_config()
        editable_fields = gconfig.get_editable_fields(self.model)

        if "delete_selected" in actions:
            del actions["delete_selected"]

        if "number" not in editable_fields:
            if "move_candidates_up" in actions:
                del actions["move_candidates_up"]
            if "move_candidates_down" in actions:
                del actions["move_candidates_down"]

        if "has_signed_declaration" not in editable_fields:
            if "check_has_signed_declaration" in actions:
                del actions["check_has_signed_declaration"]
            if "uncheck_has_signed_declaration" in actions:
                del actions["uncheck_has_signed_declaration"]

        if "we_have_declaration" not in editable_fields:
            if "check_we_have_declaration" in actions:
                del actions["check_we_have_declaration"]
            if "uncheck_we_have_declaration" in actions:
                del actions["uncheck_we_have_declaration"]

        if "is_declaration_handed_in" not in editable_fields:
            if "check_is_declaration_handed_in" in actions:
                del actions["check_is_declaration_handed_in"]
            if "uncheck_is_declaration_handed_in" in actions:
                del actions["uncheck_is_declaration_handed_in"]

        if "is_decision_ok" not in editable_fields:
            if "check_is_decision_ok" in actions:
                del actions["check_is_decision_ok"]
            if "uncheck_is_decision_ok" in actions:
                del actions["uncheck_is_decision_ok"]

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

    @admin.display(description="kandidátní listina")
    def candidates_list_link(self, obj):
        return mark_safe(
            f"{obj.candidates_list.change_link()} ({obj.candidates_list.election.short_name})"
        )

    @admin.display(description="navrhucící strana")
    def nominated_by_shortcut(self, obj):
        return obj.nominated_by.shortcut

    @admin.display(description="politická příslušnost")
    def affiliation_shortcut(self, obj):
        return obj.affiliation.shortcut

    @admin.display(description="č.", ordering="number")
    def number_short(self, obj):
        return obj.number

    @admin.display(description="PDF pro tisk")
    def declaration_pdf_link(self, obj):
        if not obj.candidates_list.election.is_declaration_ready:
            return "-"

        if obj.candidates_list.election.type in [
            Election.Type.MUNICIPAL,
            Election.Type.EUROPEAN,
            Election.Type.REGIONAL,
        ]:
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
                bool_icon_optional(obj.is_declaration_file_ok, "v pořádku"),
                bool_icon_optional(obj.we_have_declaration, "máme originál"),
                bool_icon_optional(obj.is_declaration_handed_in, "odevzdáno na úřad"),
            ]
            return mark_safe("".join(icons))
        return ""

    @admin.display(
        description=mark_safe(
            '<abbr title="(člen/RegP) (primárky/doplnění) (veřejný profil) (fotografie) (podmínky kandidatury)">dohled</abbr>'
        )
    )
    def conditions_checks(self, obj):
        if obj and obj.is_nominated_by_pirates:
            icons = [
                obj.is_member_or_supporter_icon(),
                bool_icon(obj.is_decision_ok, "primárky/doplnění"),
                obj.has_cv_icon(),
                obj.has_photo_icon(),
                bool_icon(obj.meets_the_conditions, "podmínky kandidatury"),
            ]
            return mark_safe("".join(icons))
        return ""

    @admin.display(description="podmínky kandidatury")
    def conditions_info(self, obj):
        if not obj.is_nominated_by_pirates:
            return "Volební dohled se týká pouze kandidátů navržených Piráty."

        info = (
            '<p><a href="https://wiki.pirati.cz/rules/vr#podminky_kandidatury">VŘ § 10 Podmínky kandidatury</a>:</p>'
            "<p>(1) Ve volbách za Českou pirátskou stranu smí kandidovat pouze její člen nebo registrovaný příznivec, který ke dni podání kandidátní listiny<br>"
            "&nbsp;&nbsp;&nbsp;a) <b>podepsal čestné prohlášení, které obsahuje</b> náležitosti podle volebního zákona a <b>souhlas kandidáta s demokratickým minimem, kodexem pro danou veřejnou funkci</b>, pokud byl schválen <b>a programem pro dané volby</b>, a<br>"
            "&nbsp;&nbsp;&nbsp;b) vystavil ve vyhrazené části webu strany svou prezentaci s fotografií, životopisem, případně osobními prioritami ve stanoveném formátu; prezentaci kandidáta může s jeho souhlasem vystavit i jiný člen nebo registrovaný příznivec, a<br>"
            "&nbsp;&nbsp;&nbsp;c) nekandiduje souběžně do více funkcí, jejichž neslučitelnost stanoví zákon nebo program strany.</p>"
        )
        if not obj.is_photo_and_profile_mandatory:
            info += (
                '<p><a href="https://wiki.pirati.cz/rules/vr#a_komunalni_volby">VŘ § 20a Komunální volby</a>:</p>'
                "<p>(5) V případě, že nemá jít o lídra ani čelního kandidáta, nemusí být kandidát členem ani registrovaným příznivcem České pirátské strany a nevztahuje se na něj ustanovení § 10 odst. (2) písm. b)."
            )

        return mark_safe(info)


@admin.register(ElectionParty)
class ElectionPartyAdmin(
    ModelPermissionsMixin, admin.ModelAdmin, ReadonlyAltFieldsMixin
):
    actions = None
    preserve_filters = True
    form = ElectionPartyForm

    list_display = (
        "shortcut",
        "name",
        "mvcr_id",
        "is_terminated_alt",
        "is_blocked_alt",
        "candidates_list_count",
        "candidates_count",
    )
    list_filter = ("is_terminated", "is_blocked")

    fields = (
        "shortcut",
        "name",
        "mvcr_id",
        "is_terminated",
        "is_blocked",
        "candidates_list_count",
        "candidates_count",
    )

    search_fields = ("name", "shortcut")

    readonly_fields_alts = (
        ("is_terminated", "is_terminated_alt"),
        ("is_blocked", "is_blocked_alt"),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        qs = qs.annotate(candidates_list_count=Count("candidateslist", distinct=True))
        return qs.annotate(
            candidates_count=Count("nominated_candidates", distinct=True)
        )

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        restricted_fields = None
        if obj and obj.shortcut in [
            INDEPENDENT_PARTY_SHORTCUT,
            NO_PARTY_AFFILIATION_SHORTCUT,
        ]:
            restricted_fields = ["mvcr_id", "is_terminated", "is_blocked"]
        gconfig = request.user.get_active_group_config()
        fields = gconfig.filter_fields(self.model, fields, restricted_fields)
        return self.replace_readonly_alts_in_fields(request, fields, obj)

    def get_team_for_restrictions(self, obj):
        return None

    @admin.display(description="kandidátní listiny")
    def candidates_list_count(self, obj):
        return format_html(
            '<a href="{}?parties__id__exact={}">{}</a>',
            reverse("admin:elections_candidateslist_changelist"),
            obj.id,
            obj.candidates_list_count,
        )

    @admin.display(description="nominanti")
    def candidates_count(self, obj):
        return format_html(
            '<a href="{}?nominated_by__id__exact={}">{}</a>',
            reverse("admin:elections_candidate_changelist"),
            obj.id,
            obj.candidates_count,
        )
