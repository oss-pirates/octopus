from dataclasses import dataclass
from functools import partialmethod, reduce
from operator import or_

from django.db.models import Q

from applications.models import (
    MembershipApplication,
    PaperApplication,
    SupporterApplication,
    VerificationApplication,
)
from elections.models import Candidate, CandidatesList, ElectionParty
from notifications.models import Notification
from organization.config import MembershipCondition
from organization.models import Group, GroupMembership, Team, TeamMembership
from payments.models import Payment
from people.models import (
    MemberProxy,
    Person,
    PersonEvent,
    PersonEventSyncProxy,
    SupporterProxy,
)

###############################################################################
# Svaté tabulky oprávnění pro fieldy v modelech
#
# Fieldy jsou přímo z Model nebo z ModelAdmin (např. PeopleAdmin.forum_link)
# Co se ve skutečnosti zobrazí záleží taky na ModelAdmin.fieldsets

W = "write"
R = "read"
_ = "none"

COL_KK = 0
COL_TO = 1
COL_AO = 2
COL_KAS = 3
COL_PO = 4
COL_KOKS = 5
COL_PKS = 6
COL_PMS = 7

# fmt: off

person_row_permissions = {
    # field,                        KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "application_exists":           (R,  R,  R,  R,  _,  _,  _,  _),
    "applying_first_time":          (R,  R,  R,  _,  _,  _,  R,  R),
    "birth_date":                   (R,  R,  W,  R,  R,  R,  _,  _),
    "can_be_contacted":             (R,  R,  W,  R,  R,  R,  R,  R),
    "citizenship":                  (R,  R,  W,  R,  _,  _,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R),
    "contact_address_city":         (R,  R,  W,  R,  R,  R,  R,  R),
    "contact_address_is_same":      (R,  R,  R,  R,  R,  R,  R,  R),
    "contact_address_name":         (R,  R,  W,  R,  R,  R,  R,  R),
    "contact_address_street":       (R,  R,  W,  R,  R,  R,  R,  R),
    "contact_address_visibility":   (R,  R,  W,  R,  R,  R,  R,  R),
    "contact_address_zip":          (R,  R,  W,  R,  R,  R,  R,  R),
    "contact_email":                (_,  _,  W,  _,  _,  _,  _,  _),
    "contact_email_link":           (R,  R,  R,  R,  R,  R,  R,  R),
    "contact_email_visibility":     (R,  R,  W,  R,  R,  R,  R,  R),
    "criminal_record":              (R,  R,  R,  _,  _,  _,  R,  R),
    "databox_id":                   (R,  R,  W,  R,  R,  R,  R,  R),
    "databox_id_visibility":        (R,  R,  W,  R,  R,  R,  R,  R),
    "degree_after_name":            (R,  R,  W,  R,  R,  R,  R,  R),
    "degree_before_name":           (R,  R,  W,  R,  R,  R,  R,  R),
    "display_first_name":           (R,  R,  W,  R,  R,  R,  R,  R),
    "display_last_name":            (R,  R,  W,  R,  R,  R,  R,  R),
    "forum_id":                     (_,  W,  _,  _,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "gender":                       (R,  R,  W,  R,  _,  _,  _,  _),
    "guest_team_info":              (R,  R,  R,  R,  R,  R,  R,  R),
    "has_nda":                      (R,  R,  W,  R,  R,  R,  R,  R),
    "history_change_reason":        (_,  W,  W,  _,  W,  W,  W,  W),
    "home_team_info":               (R,  R,  R,  R,  R,  R,  R,  R),
    "is_display_name_approved":     (R,  R,  W,  R,  R,  R,  R,  R),
    "is_membership_banned":         (R,  R,  R,  R,  R,  R,  R,  R),
    "is_membership_banned_alt":     (R,  R,  R,  R,  R,  R,  R,  R),
    "is_supporter_banned":          (R,  R,  R,  R,  R,  R,  R,  R),
    "is_supporter_banned_alt":      (R,  R,  R,  R,  R,  R,  R,  R),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "keycloak_id":                  (_,  W,  _,  _,  _,  _,  _,  _),
    "keycloak_id_link":             (_,  R,  _,  _,  _,  _,  _,  _),
    "knowledge":                    (R,  R,  R,  R,  R,  R,  R,  R),
    "last_payment":                 (R,  W,  R,  R,  R,  R,  R,  R),
    "next_payment":                 (R,  W,  R,  R,  R,  R,  R,  R),
    "note":                         (R,  W,  W,  R,  W,  W,  W,  W),
    "occupation":                   (R,  R,  W,  R,  R,  R,  R,  R),
    "official_first_name":          (R,  R,  W,  R,  R,  R,  R,  R),
    "official_last_name":           (R,  R,  W,  R,  R,  R,  R,  R),
    "official_sex":                 (R,  R,  W,  R,  _,  _,  _,  _),
    "past_political_membership":    (R,  R,  R,  _,  _,  _,  R,  R),
    "people_db_id":                 (R,  R,  R,  R,  R,  R,  _,  _),
    "permanent_address_city":       (R,  R,  W,  R,  R,  R,  R,  R),
    "permanent_address_name":       (R,  R,  W,  R,  _,  _,  _,  _),
    "permanent_address_street":     (R,  R,  W,  R,  _,  _,  _,  _),
    "permanent_address_zip":        (R,  R,  W,  R,  _,  _,  _,  _),
    "phone":                        (R,  R,  W,  R,  R,  R,  R,  R),
    "phone_visibility":             (R,  R,  W,  R,  R,  R,  R,  R),
    "problem_tags":                 (R,  W,  W,  W,  W,  W,  W,  W),
    "system_tags":                  (_,  W,  _,  _,  _,  _,  _,  _),
    "registration_email":           (R,  W,  W,  R,  _,  _,  _,  _),
    "registration_email_link":      (R,  R,  R,  R,  R,  R,  R,  R),
    "sms_notifications":            (R,  R,  W,  R,  R,  R,  R,  R),
    "username":                     (R,  W,  W,  R,  R,  R,  R,  R),
    "zulip_id":                     (_,  R,  _,  _,  _,  _,  _,  _),
}

person_event_row_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "date":                         (R,  R,  W,  R,  R,  R,  R,  R),
    "event":                        (R,  R,  W,  R,  R,  R,  R,  R),
    "is_auto":                      (R,  R,  R,  R,  R,  R,  R,  R),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R),
    "set_by":                       (R,  R,  R,  R,  R,  R,  R,  R),
}

paper_application_row_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "scan_file":                    (R,  R,  W,  W,  W,  W,  W,  W),
    "is_in_archive":                (R,  R,  W,  W,  R,  R,  R,  R),
    "status":                       (R,  R,  W,  R,  R,  R,  R,  R),
    "person":                       (R,  R,  W,  W,  W,  W,  W,  W),
}

membership_application_row_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "acceptation_link":             (R,  R,  R,  R,  R,  R,  R,  R),
    "acceptation_url":              (_,  _,  W,  _,  _,  _,  W,  W),
    "approved_by":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "changed_at":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R),
    "confirmed_by":                 (R,  R,  R,  R,  R,  R,  R,  R),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "created_by":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "has_payment":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "is_approved_with_link":        (R,  R,  R,  R,  R,  R,  R,  R),
    "is_confirmed_with_link":       (R,  R,  R,  R,  R,  R,  R,  R),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "paper_application_status":     (R,  R,  R,  R,  R,  R,  R,  R),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "print_pdf_link":               (R,  R,  R,  _,  R,  R,  R,  R),
    "redmine_issue_link":           (R,  R,  R,  R,  R,  R,  R,  R),
    "redmine_issue_link_short":     (R,  R,  R,  R,  R,  R,  R,  R),
    "redmine_issue_url":            (_,  _,  W,  _,  _,  W,  W,  W),
    "team_name":                    (R,  R,  R,  R,  R,  R,  R,  R),
}

payment_row_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "account_name":                 (R,  R,  R,  R,  R,  R,  R,  R),
    "account_number":               (R,  R,  R,  R,  R,  R,  R,  R),
    "account_number_full":          (R,  R,  R,  R,  R,  R,  R,  R),
    "amount":                       (R,  R,  R,  R,  R,  R,  R,  R),
    "amount_with_currency":         (R,  R,  R,  R,  R,  R,  R,  R),
    "bank_code":                    (R,  R,  R,  R,  R,  R,  R,  R),
    "bank_name":                    (R,  R,  R,  R,  R,  R,  R,  R),
    "bic":                          (R,  R,  R,  R,  R,  R,  R,  R),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R),
    "comment":                      (R,  R,  R,  R,  R,  R,  R,  R),
    "constant_symbol":              (R,  R,  R,  R,  R,  R,  R,  R),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R),
    "currency":                     (R,  R,  R,  R,  R,  R,  R,  R),
    "date":                         (R,  R,  R,  R,  R,  R,  R,  R),
    "executor":                     (R,  R,  R,  R,  R,  R,  R,  R),
    "history_change_reason":        (_,  _,  W,  _,  _,  _,  _,  _),
    "instruction_id":               (R,  R,  R,  R,  R,  R,  R,  R),
    "is_paired_automatically":      (R,  R,  R,  R,  R,  R,  R,  R),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R),
    "person":                       (R,  R,  R,  R,  R,  R,  R,  R),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "recipient_message":            (R,  R,  R,  R,  R,  R,  R,  R),
    "reference":                    (R,  R,  R,  R,  R,  R,  R,  R),
    "specific_symbol":              (R,  R,  R,  R,  R,  R,  R,  R),
    "specification":                (R,  R,  R,  R,  R,  R,  R,  R),
    "transaction_id":               (R,  R,  R,  R,  R,  R,  R,  R),
    "type":                         (R,  R,  R,  R,  R,  R,  R,  R),
    "user_identification":          (R,  R,  R,  R,  R,  R,  R,  R),
    "variable_symbol":              (R,  R,  R,  R,  R,  R,  R,  R),
}

candidate_row_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "affiliation":                  (R,  R,  W,  R,  R,  R,  R,  R),
    "age":                          (R,  R,  R,  R,  R,  R,  R,  R),
    "birth_date":                   (R,  R,  W,  R,  R,  R,  R,  R),
    "candidates_list":              (R,  R,  W,  R,  R,  R,  R,  R),
    "degree_after_name":            (R,  R,  W,  R,  R,  R,  R,  R),
    "degree_before_name":           (R,  R,  W,  R,  R,  R,  R,  R),
    "email":                        (R,  R,  W,  R,  R,  R,  R,  R),
    "first_name":                   (R,  R,  W,  R,  R,  R,  R,  R),
    "full_name":                    (R,  R,  R,  R,  R,  R,  R,  R),
    "has_cv":                       (R,  R,  W,  R,  R,  R,  R,  R),
    "has_photo":                    (R,  R,  W,  R,  R,  R,  R,  R),
    "has_signed_declaration":       (R,  R,  W,  R,  R,  R,  R,  R),
    "last_name":                    (R,  R,  W,  R,  R,  R,  R,  R),
    "nominated_by":                 (R,  R,  W,  R,  R,  R,  R,  R),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R),
    "number":                       (R,  R,  W,  R,  R,  R,  R,  R),
    "occupation":                   (R,  R,  W,  R,  R,  R,  R,  R),
    "official_sex":                 (R,  R,  W,  R,  R,  R,  R,  R),
    "person":                       (R,  R,  W,  R,  R,  R,  R,  R),
    "person_email":                 (R,  R,  R,  R,  R,  R,  R,  R),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R),
    "person_phone":                 (R,  R,  R,  R,  R,  R,  R,  R),
    "phone":                        (R,  R,  W,  R,  R,  R,  R,  R),
    "residence":                    (R,  R,  W,  R,  R,  R,  R,  R),
}

election_party_row_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    "can_affiliate":                (R,  R,  W,  R,  R,  R,  R,  R),
    "can_nominate":                 (R,  R,  W,  R,  R,  R,  R,  R),
    "name":                         (R,  R,  W,  R,  R,  R,  R,  R),
    "order":                        (R,  R,  W,  R,  R,  R,  R,  R),
    "shortcut":                     (R,  R,  W,  R,  R,  R,  R,  R),
}

# fmt: on

MODEL_PERMISSIONS = {
    Person: person_row_permissions,
    MemberProxy: person_row_permissions,
    MembershipApplication: membership_application_row_persmissions,
    SupporterProxy: person_row_permissions,
    PersonEvent: person_event_row_persmissions,
    PaperApplication: paper_application_row_persmissions,
    Payment: payment_row_permissions,
    Candidate: candidate_row_permissions,
    ElectionParty: election_party_row_permissions,
}

###############################################################################
# Standardní Django auth permissions

default_permissions = [
    "view_person",
    "change_person",
    "view_memberproxy",
    "change_memberproxy",
    "view_supporterproxy",
    "change_supporterproxy",
    "view_personevent",
    "view_team",
    "view_teammembership",
    "view_verificationapplication",
    "view_supporterapplication",
    "view_membershipapplication",
    "view_paperapplication",
    "change_paperapplication",
    "view_payment",
    "view_teampaymentssummaryproxy",
    "view_news",
    "view_notification",
    "view_group",
    "view_groupmembership",
    "view_groupmembershiplog",
    "view_election",
    "view_electionparty",
    "view_candidate",
    "view_candidateslist",
]

teams_persmissions = [
    "change_team",
    "add_teammembership",
    "change_teammembership",
    "delete_teammembership",
]

groups_persmissions = [
    "change_group",
    "delete_groupmembership",
]

email_template_permissions = [
    "add_emailtemplate",
    "change_emailtemplate",
]

news_permisions = [
    "add_news",
    "change_news",
    "delete_news",
]

elections_view_permissions = [
    "view_election",
    "view_electionparty",
    "view_candidate",
    "view_candidateslist",
]

elections_edit_permissions = [
    "add_election",
    "add_electionparty",
    "add_candidate",
    "add_candidateslist",
    "change_election",
    "change_electionparty",
    "change_candidate",
    "change_candidateslist",
]

###############################################################################
# Tabulky omezení přístupu k datům v rámci modelů

A = "all"
RA = "region_all"  # KS a podřízená MS
RO = "region_only"  # KS jen nezařazení do MS
DA = "district_all"

# fmt: off

MODEL_VIEW_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    CandidatesList:                 (A,  A,  A,  A,  A,  A,  A,  A ),
    Candidate:                      (A,  A,  A,  A,  A,  A,  A,  A ),
    Group:                          (A,  A,  A,  A,  A,  A,  A,  A ),
    GroupMembership:                (A,  A,  A,  A,  A,  A,  A,  A ),
    MembershipApplication:          (A,  A,  A,  A,  A,  A,  RA, RA),
    Notification:                   (A,  A,  A,  A,  A,  RA, RA, DA),
    PaperApplication:               (A,  A,  A,  A,  A,  RA, RA, DA),
    Payment:                        (A,  A,  A,  A,  A,  A,  A,  A ),
    Person:                         (A,  A,  A,  A,  A,  A,  RA, DA),
    PersonEvent:                    (A,  A,  A,  A,  A,  A,  RA, DA),
    SupporterApplication:           (A,  A,  A,  A,  A,  A,  RA, RA),
    Team:                           (A,  A,  A,  A,  A,  A,  A,  A ),
    TeamMembership:                 (A,  A,  A,  A,  A,  A,  A,  A ),
    VerificationApplication:        (A,  A,  A,  A,  A,  A,  RA, RA),
}

MODEL_VIEW_RESTRICTIONS[MemberProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[SupporterProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[PersonEventSyncProxy] = MODEL_VIEW_RESTRICTIONS[PersonEvent]

MODEL_CHANGE_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    MembershipApplication:          (_,  _,  A,  _,  _,  RA, RO, DA),
}

MODEL_PROCESS_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS
    MembershipApplication:          (_,  _,  A,  _,  _,  _,  RO, DA),
    SupporterApplication:           (_,  _,  A,  _,  _,  _,  RO, DA),
    VerificationApplication:        (_,  _,  A,  _,  _,  _,  RA, RA),
}

# fmt: on


###############################################################################
# Konfigurace Django AuthGroup pro oprávnění


def get_fields(table, column):
    return {k for k, v in table.items() if v[column] in (R, W)}


def get_readonly_fields(table, column):
    return {k for k, v in table.items() if v[column] == R}


@dataclass(frozen=True)
class AuthGroupConfig:
    """
    Konfigurace Django AuthGroup pro oprávnění.

    Skupina se identifikuje podle `name`, tak je neměň!!!

    can_be_limited_by_region = lze filtrovat dle region
    can_be_limited_by_district = lze filtrovat lidi district
    """

    name: str  # AuthGroup.name
    permissions: list  # AuthGroup.permissions
    bound_roles: set  # {MembershipCondition(), ...}
    table_column: int
    can_be_limited_by_region: bool = False
    can_be_limited_by_district: bool = False
    requires_nda: bool = True

    def get_fields(self, model):
        return get_fields(MODEL_PERMISSIONS[model], self.table_column)

    def get_readonly_fields(self, model):
        return get_readonly_fields(MODEL_PERMISSIONS[model], self.table_column)

    def filter_fields(self, model, fields, restricted_fields=None):
        """
        Filtr na ModelAdmin.fields pro ModelAdmin.get_fields()
        """
        fields = [f for f in fields if f in self.get_fields(model)]
        if restricted_fields:
            fields = [f for f in fields if f not in restricted_fields]
        return fields

    def filter_fieldsets(self, model, fieldsets, restricted_fields=None):
        """
        Filtr na ModelAdmin.fieldsets pro ModelAdmin.get_fieldsets()
        """
        out = []
        for name, fset in fieldsets:
            fields = tuple(self.filter_fields(model, fset["fields"], restricted_fields))
            if fields:
                if "classes" in fset:
                    out.append((name, {"fields": fields, "classes": fset["classes"]}))
                else:
                    out.append((name, {"fields": fields}))
        return out

    def get_user_regions(self, user):
        """
        Vrátí QuerySet uživatelových KS dle bound_roles a TeamMembership uživatele.
        """
        if not self.can_be_limited_by_region:
            raise RuntimeError(
                "AuthGroupConfig.get_user_regions() available only when can_be_limited_by_region=True."
            )
        cond = reduce(or_, (r.as_q() for r in self.bound_roles))
        memberships = user.person.teammembership_set.active().filter(cond)
        return Team.objects.filter(
            # podmínka pro KS -> KOKS ; KS -> PMS
            Q(type=Team.KS, child__teammembership__in=memberships)
            # podmínka pro KS -> MS -> PMS
            | Q(type=Team.KS, child__child__teammembership__in=memberships)
        ).distinct()

    def get_user_districts(self, user):
        """
        Vrátí QuerySet uživatelových MS dle bound_roles a TeamMembership uživatele.
        """
        if not self.can_be_limited_by_district:
            raise RuntimeError(
                "AuthGroupConfig.get_user_districts() available only when can_be_limited_by_district=True."
            )
        cond = reduce(or_, (r.as_q() for r in self.bound_roles))
        memberships = user.person.teammembership_set.active().filter(cond)
        return Team.objects.filter(
            # podmínka pro MS -> PMS
            type=Team.MS,
            child__teammembership__in=memberships,
        ).distinct()

    def limit_by(self, table, value, model):
        return table[model][self.table_column] == value

    limit_view_by_region = partialmethod(limit_by, MODEL_VIEW_RESTRICTIONS, RA)
    limit_view_by_region_only = partialmethod(limit_by, MODEL_VIEW_RESTRICTIONS, RO)
    limit_view_by_district = partialmethod(limit_by, MODEL_VIEW_RESTRICTIONS, DA)
    limit_change_by_region = partialmethod(limit_by, MODEL_CHANGE_RESTRICTIONS, RA)
    limit_change_by_region_only = partialmethod(limit_by, MODEL_CHANGE_RESTRICTIONS, RO)
    limit_change_by_district = partialmethod(limit_by, MODEL_CHANGE_RESTRICTIONS, DA)
    limit_process_by_region = partialmethod(limit_by, MODEL_PROCESS_RESTRICTIONS, RA)
    limit_process_by_region_only = partialmethod(
        limit_by, MODEL_PROCESS_RESTRICTIONS, RO
    )
    limit_process_by_district = partialmethod(limit_by, MODEL_PROCESS_RESTRICTIONS, DA)


# skupina se identifikuje podle `name`, tak je neměň!!!
AUTH_GROUPS = {
    gconfig.name: gconfig
    for gconfig in (
        AuthGroupConfig(
            name="Admin TO",
            bound_roles={
                MembershipCondition(shortcut="TO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="TO-admin", role=TeamMembership.MEMBER),
            },
            permissions=(
                default_permissions
                + teams_persmissions
                + groups_persmissions
                + email_template_permissions
                + news_permisions
                + [
                    "add_theme",
                    "view_theme",
                    "change_theme",
                    "delete_theme",
                    "view_personeventsyncproxy",
                    "add_team",
                    "delete_personevent",
                    "view_archived_paper_applications",
                ]
            ),
            table_column=COL_TO,
        ),
        AuthGroupConfig(
            name="Správce AO",
            bound_roles={
                MembershipCondition(shortcut="AO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="AO-admin", role=TeamMembership.MEMBER),
            },
            permissions=(
                default_permissions
                + teams_persmissions
                + groups_persmissions
                + email_template_permissions
                + news_permisions
                + elections_edit_permissions
                + [
                    "add_personevent",
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "confirm_membership",
                    "change_membershipapplication",
                    "add_paperapplication",
                    "change_paperapplication",
                    "view_archived_paper_applications",
                    "view_personeventsyncproxy",
                    "transfer_person",
                    "manage_guest_membership",
                    "add_team",
                    "change_payment",
                    "can_pair_payments",
                    "approve_display_name",
                ]
            ),
            table_column=COL_AO,
        ),
        AuthGroupConfig(
            name="Správce KaS",
            bound_roles={
                MembershipCondition(shortcut="KaS", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="KaS", role=TeamMembership.MEMBER),
            },
            permissions=default_permissions
            + [
                "add_paperapplication",
                "change_paperapplication",
                "view_archived_paper_applications",
            ],
            table_column=COL_KAS,
        ),
        AuthGroupConfig(
            name="Správce PO",
            bound_roles={
                MembershipCondition(shortcut="PO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="PO", role=TeamMembership.DEPUTY_1),
            },
            permissions=default_permissions,
            table_column=COL_PO,
        ),
        AuthGroupConfig(
            name="KoKs",
            bound_roles={
                MembershipCondition(type=Team.KOKS, role=TeamMembership.MEMBER)
            },
            permissions=default_permissions
            + [
                "add_paperapplication",
                "change_membershipapplication",
            ],
            table_column=COL_KOKS,
            can_be_limited_by_region=True,
        ),
        AuthGroupConfig(
            name="Člen PKS",
            bound_roles={
                MembershipCondition(type=Team.PKS, role=TeamMembership.HEAD),
                MembershipCondition(type=Team.PKS, role=TeamMembership.DEPUTY_1),
                MembershipCondition(type=Team.PKS, role=TeamMembership.DEPUTY_2),
                MembershipCondition(type=Team.PKS, role=TeamMembership.DEPUTY_3),
                MembershipCondition(type=Team.PKS, role=TeamMembership.DEPUTY_4),
            },
            permissions=(
                default_permissions
                + [
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "change_membershipapplication",
                    "add_paperapplication",
                ]
            ),
            table_column=COL_PKS,
            can_be_limited_by_region=True,
        ),
        AuthGroupConfig(
            name="Člen PMS",
            bound_roles={
                MembershipCondition(type=Team.PMS, role=TeamMembership.HEAD),
                MembershipCondition(type=Team.PMS, role=TeamMembership.DEPUTY_1),
                MembershipCondition(type=Team.PMS, role=TeamMembership.DEPUTY_2),
                MembershipCondition(type=Team.PMS, role=TeamMembership.DEPUTY_3),
                MembershipCondition(type=Team.PMS, role=TeamMembership.DEPUTY_4),
            },
            permissions=(
                default_permissions
                + [
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "change_membershipapplication",
                    "add_paperapplication",
                ]
            ),
            table_column=COL_PMS,
            can_be_limited_by_region=True,
            can_be_limited_by_district=True,
        ),
        AuthGroupConfig(
            name="Člen KK",
            bound_roles={
                MembershipCondition(shortcut="KK", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="KK", role=TeamMembership.DEPUTY_1),
                MembershipCondition(shortcut="KK", role=TeamMembership.MEMBER),
            },
            permissions=default_permissions,
            table_column=COL_KK,
        ),
        AuthGroupConfig(
            name="Člen RV",
            bound_roles={
                MembershipCondition(
                    shortcut="RV", role=TeamMembership.CF_REPRESENTATIVE
                ),
                MembershipCondition(
                    shortcut="RV", role=TeamMembership.KF_REPRESENTATIVE
                ),
            },
            permissions=elections_view_permissions + ["change_candidate"],
            table_column=COL_RV,
            requires_nda=False,
        ),
    )
}
