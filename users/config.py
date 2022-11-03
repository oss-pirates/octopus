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
from comments.models import Comment
from elections.models import Candidate, CandidatesList, Election, ElectionParty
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
from profiles.models import Profile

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
COL_RV = 8
COL_CVS = 9

# fmt: off

person_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "application_exists":           (R,  R,  R,  R,  _,  _,  _,  _,  _,  _),
    "applying_first_time":          (R,  R,  R,  _,  _,  _,  R,  R,  _,  _),
    "birth_date":                   (R,  R,  W,  R,  R,  R,  _,  _,  _,  _),
    "can_be_contacted":             (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "citizenship":                  (R,  R,  W,  R,  _,  _,  _,  _,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_city":         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_is_same":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_name":         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_street":       (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_visibility":   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "contact_address_zip":          (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "contact_email":                (_,  _,  W,  _,  _,  _,  _,  _,  _,  _),
    "contact_email_link":           (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "contact_email_visibility":     (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "criminal_record":              (R,  R,  R,  _,  _,  _,  R,  R,  _,  _),
    "databox_id":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "databox_id_visibility":        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "degree_after_name":            (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "degree_before_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "display_first_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "display_last_name":            (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "forum_id":                     (_,  W,  _,  _,  _,  _,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "gender":                       (R,  R,  W,  R,  _,  _,  _,  _,  _,  _),
    "guest_team_info":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_nda":                      (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "history_change_reason":        (_,  W,  W,  _,  W,  W,  W,  W,  _,  _),
    "home_team_info":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_display_name_approved":     (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "is_membership_banned":         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_membership_banned_alt":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_supporter_banned":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_supporter_banned_alt":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "keycloak_id":                  (_,  W,  _,  _,  _,  _,  _,  _,  _,  _),
    "keycloak_id_link":             (_,  R,  _,  _,  _,  _,  _,  _,  _,  _),
    "knowledge":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "last_payment":                 (R,  W,  R,  R,  R,  R,  R,  R,  _,  _),
    "next_payment":                 (R,  W,  R,  R,  R,  R,  R,  R,  _,  _),
    "note":                         (R,  W,  W,  R,  W,  W,  W,  W,  _,  _),
    "occupation":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "official_first_name":          (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "official_last_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "official_sex":                 (R,  R,  W,  R,  _,  _,  _,  _,  _,  _),
    "past_political_membership":    (R,  R,  R,  _,  _,  _,  R,  R,  _,  _),
    "people_db_id":                 (R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "permanent_address_city":       (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "permanent_address_name":       (R,  R,  W,  R,  _,  R,  R,  R,  _,  _),
    "permanent_address_street":     (R,  R,  W,  R,  _,  R,  R,  R,  _,  _),
    "permanent_address_zip":        (R,  R,  W,  R,  _,  R,  R,  R,  _,  _),
    "phone":                        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "phone_visibility":             (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "problem_tags":                 (R,  W,  W,  W,  W,  W,  W,  W,  _,  _),
    "registration_email":           (R,  W,  W,  R,  _,  _,  _,  _,  _,  _),
    "registration_email_link":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "sms_notifications":            (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "system_tags":                  (_,  W,  _,  _,  _,  _,  _,  _,  _,  _),
    "username":                     (R,  W,  W,  R,  R,  R,  R,  R,  _,  _),
    "zulip_id":                     (_,  R,  _,  _,  _,  _,  _,  _,  _,  _),
}

person_event_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "date":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "event":                        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "is_auto":                      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "set_by":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
}

paper_application_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "scan_file":                    (R,  R,  W,  W,  W,  W,  W,  W,  _,  _),
    "is_in_archive":                (R,  R,  W,  W,  R,  R,  R,  R,  _,  _),
    "status":                       (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "person":                       (R,  R,  W,  W,  W,  W,  W,  W,  _,  _),
}

membership_application_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "acceptation_link":             (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "acceptation_url":              (_,  _,  W,  _,  _,  _,  W,  W,  _,  _),
    "approved_by":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "changed_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "confirmed_by":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "created_by":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_payment":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_approved_with_link":        (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_confirmed_with_link":       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "paper_application_status":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "print_pdf_link":               (R,  R,  R,  _,  R,  R,  R,  R,  _,  _),
    "redmine_issue_link":           (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "redmine_issue_link_short":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "redmine_issue_url":            (_,  _,  W,  _,  _,  W,  W,  W,  _,  _),
    "team_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
}

payment_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "account_name":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "account_number":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "account_number_full":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "amount":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "amount_with_currency":         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "bank_code":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "bank_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "bic":                          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "comment":                      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "constant_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "currency":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "date":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "executor":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "history_change_reason":        (_,  _,  W,  _,  _,  _,  _,  _,  _,  _),
    "instruction_id":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_paired_automatically":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _),
    "person":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "recipient_message":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "reference":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "specific_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "specification":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "transaction_id":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "type":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "user_identification":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "variable_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
}

candidate_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "affiliation":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "age":                          (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "birth_date":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "birth_date_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "candidates_list":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "comments":                     (R,  R,  W,  R,  R,  W,  W,  W,  W,  R),
    "conditions_info":              (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "decision_url":                 (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "decision_url_link":            (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "declaration_file":             (R,  R,  W,  _,  _,  W,  W,  W,  R,  _),
    "declaration_pdf_link":         (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "degree_after_name":            (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "degree_before_name":           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "email":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "extra_file":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "first_name":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "full_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "has_cv":                       (R,  R,  R,  R,  R,  R,  R,  R,  W,  R),
    "has_cv_icon":                  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "has_photo":                    (R,  R,  R,  R,  R,  R,  R,  R,  W,  R),
    "has_photo_icon":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "has_signed_declaration":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "is_decision_ok":               (R,  R,  R,  R,  R,  R,  R,  R,  W,  R),
    "is_declaration_file_ok":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "is_declaration_handed_in":     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "is_member_or_supporter_icon":  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "last_name":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "meets_the_conditions":         (R,  R,  R,  R,  R,  R,  R,  R,  W,  R),
    "nominated_by":                 (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "number":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "occupation":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "occupation_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "official_sex":                 (R,  R,  W,  _,  _,  W,  W,  W,  R,  _),
    "official_sex_alt":             (R,  R,  R,  _,  _,  R,  R,  R,  R,  _),
    "permanent_address":            (R,  R,  W,  _,  _,  W,  W,  W,  _,  _),
    "person":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "person_email":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "person_phone":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "phone":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "position":                     (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "profile_url":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "profile_url_link":             (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "residence":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "residence_alt":                (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "status":                       (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "we_have_declaration":          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
}

candidates_list_field_permissions = {
    # field,                           KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "agent":                          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_address":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_databox_id":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_email":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_first_name":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_info":                     (R,  R,  R,  _,  _,  R,  R,  R,  _,  _),
    "agent_last_name":                (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_phone":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_address":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_databox_id":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_email":         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_first_name":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_info":          (R,  R,  R,  _,  _,  R,  R,  R,  _,  _),
    "agent_substitute_last_name":     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "agent_substitute_phone":         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "candidates_count":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "comments":                       (R,  R,  W,  R,  R,  W,  W,  W,  W,  R),
    "contract_file":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "contract_ratification_url":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "contract_ratification_url_link": (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "elected_num":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "election":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "extended_head_num":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "is_frozen":                      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "is_handed_in":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "location":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "municipality_address_city":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "municipality_address_name":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "municipality_address_street":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "municipality_address_zip":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "municipality_verification_file": (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "official_location":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "parties":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "places":                         (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "program_url":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "program_url_link":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "substitutes_num":                (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "team":                           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "team_name":                      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "title":                          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "type":                           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "type_short":                     (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
}

election_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "announced_date":               (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "candidate_cancel_deadline":    (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "candidates_deadline":          (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "coalition_intention_deadline": (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "coalition_signing_deadline":   (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "common_program_url":           (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "common_program_url_link":      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "first_round_end":              (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "first_round_start":            (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "is_actual":                    (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "our_candidates_deadline":      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "our_ovk_deadline":             (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "ovk_deadline":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "primary_elections_deadline":   (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "second_round_end":             (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "second_round_start":           (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "type":                         (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "year":                         (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
}

election_party_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "is_blocked":                   (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "is_blocked_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "is_terminated":                (R,  R,  W,  R,  R,  R,  R,  R,  R,  R),
    "is_terminated_alt":            (R,  R,  R,  R,  R,  R,  R,  R,  R,  R),
    "mvcr_id":                      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "name":                         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
    "shortcut":                     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R),
}

profile_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "directory_url_link":           (R,  R,  R,  _,  R,  R,  R,  R,  _,  _),
    "email":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "facebook_url":                 (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "flickr_url":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "instagram_url":                (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "kind":                         (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "mastodon_url":                 (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "person":                       (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "person_link":                  (R,  R,  R,  _,  R,  R,  R,  R,  _,  _),
    "phone":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "photo":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "text_long":                    (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "text_short":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "tiktok_url":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "twitter_url":                  (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "web_url":                      (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
    "youtube_url":                  (R,  R,  W,  _,  R,  W,  W,  W,  _,  _),
}

group_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    "config":                       (_,  W,  _,  _,  _,  _,  _,  _,  _,  _),
    "config_link":                  (_,  R,  R,  _,  _,  _,  _,  _,  _,  _),
    "forum_id":                     (_,  W,  W,  _,  _,  _,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "management":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "members_count":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "name":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "note":                         (R,  W,  W,  R,  R,  R,  R,  R,  _,  _),
    "rejman_code":                  (R,  W,  R,  R,  R,  R,  R,  R,  _,  _),
    "shortcut":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "sync_to_forum":                (R,  W,  W,  R,  R,  R,  R,  R,  _,  _),
    "sync_to_keycloak":             (R,  W,  R,  R,  R,  R,  R,  R,  _,  _),
    "sync_to_nextcloud":            (R,  W,  R,  R,  R,  R,  R,  R,  _,  _),
    "sync_status"      :            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "team":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "team_link":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "voting":                       (R,  W,  W,  R,  R,  R,  R,  R,  _,  _),
}

# fmt: on

MODEL_PERMISSIONS = {
    Candidate: candidate_field_permissions,
    CandidatesList: candidates_list_field_permissions,
    Election: election_field_permissions,
    ElectionParty: election_party_field_permissions,
    Group: group_field_permissions,
    MemberProxy: person_field_permissions,
    MembershipApplication: membership_application_field_persmissions,
    PaperApplication: paper_application_field_persmissions,
    Payment: payment_field_permissions,
    Person: person_field_permissions,
    PersonEvent: person_event_field_persmissions,
    Profile: profile_field_permissions,
    SupporterProxy: person_field_permissions,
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
    "view_comment",
    "delete_comment",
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
    "add_groupconfig",
    "view_groupconfig",
    "change_groupconfig",
    "merge_groups",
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

elections_permissions = [
    "add_electionparty",
    "add_candidate",
    "add_candidateslist",
]

profiles_permisions = [
    "add_profile",
    "delete_profile",
]


###############################################################################
# Tabulky omezení přístupu k datům v rámci modelů

A = "all"
RA = "region_all"  # KS a podřízená MS
RO = "region_only"  # KS jen nezařazení do MS
DA = "district_all"

# fmt: off

MODEL_VIEW_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    Candidate:                      (A,  A,  A,  A,  A,  A,  A,  A,  A,  A),
    CandidatesList:                 (A,  A,  A,  A,  A,  A,  A,  A,  A,  A),
    Comment:                        (A,  A,  A,  A,  A,  A,  A,  A,  A,  A),
    Group:                          (A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    GroupMembership:                (A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    MembershipApplication:          (A,  A,  A,  A,  A,  A,  RA, RA, _,  _),
    Notification:                   (A,  A,  A,  A,  A,  RA, RA, DA, _,  _),
    PaperApplication:               (A,  A,  A,  A,  A,  RA, RA, DA, _,  _),
    Payment:                        (A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    Person:                         (A,  A,  A,  A,  A,  A,  RA, DA, _,  _),
    PersonEvent:                    (A,  A,  A,  A,  A,  A,  RA, DA, _,  _),
    Profile:                        (A,  A,  A,  _,  A,  A,  RA, DA, _,  _),
    SupporterApplication:           (A,  A,  A,  A,  A,  A,  RA, RA, _,  _),
    Team:                           (A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    TeamMembership:                 (A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    VerificationApplication:        (A,  A,  A,  A,  A,  A,  RA, RA, _,  _),
}

MODEL_VIEW_RESTRICTIONS[MemberProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[SupporterProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[PersonEventSyncProxy] = MODEL_VIEW_RESTRICTIONS[PersonEvent]

MODEL_CHANGE_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    Candidate:                      (_,  _,  A,  _,  _,  RA, RA, DA, A,  _),
    CandidatesList:                 (_,  _,  A,  _,  _,  RA, RA, DA, A,  _),
    MembershipApplication:          (_,  _,  A,  _,  _,  RA, RO, DA, _,  _),
}

MODEL_PROCESS_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS
    MembershipApplication:          (_,  _,  A,  _,  _,  _,  RO, DA, _,  _),
    SupporterApplication:           (_,  _,  A,  _,  _,  _,  RO, DA, _,  _),
    VerificationApplication:        (_,  _,  A,  _,  _,  _,  RA, RA, _,  _),
}

# fmt: on


###############################################################################
# Konfigurace Django AuthGroup pro oprávnění


def get_fields(table, column):
    return {k for k, v in table.items() if v[column] in (R, W)}


def get_editable_fields(table, column):
    return {k for k, v in table.items() if v[column] == W}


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

    def get_editable_fields(self, model):
        return get_editable_fields(MODEL_PERMISSIONS[model], self.table_column)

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
                field_options = fset.copy()
                field_options["fields"] = fields
                out.append((name, field_options))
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
            Q(type=Team.Type.KS, child__membership__in=memberships)
            # podmínka pro KS -> MS -> PMS
            | Q(type=Team.Type.KS, child__child__membership__in=memberships)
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
            type=Team.Type.MS,
            child__membership__in=memberships,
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
                MembershipCondition(shortcut="TO", role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    shortcut="TO-admin", role=TeamMembership.Role.MEMBER
                ),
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
                    "add_apitoken",
                    "view_apitoken",
                    "change_apitoken",
                    "delete_apitoken",
                    "view_taskresult",
                    "view_groupresult",
                ]
            ),
            table_column=COL_TO,
        ),
        AuthGroupConfig(
            name="Správce AO",
            bound_roles={
                MembershipCondition(shortcut="AO", role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    shortcut="AO-admin", role=TeamMembership.Role.MEMBER
                ),
            },
            permissions=(
                default_permissions
                + teams_persmissions
                + groups_persmissions
                + email_template_permissions
                + news_permisions
                + elections_permissions
                + profiles_permisions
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
                    "add_election",
                ]
            ),
            table_column=COL_AO,
        ),
        AuthGroupConfig(
            name="Správce KaS",
            bound_roles={
                MembershipCondition(type=Team.Type.KAS, role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    type=Team.Type.KAS, role=TeamMembership.Role.MEMBER
                ),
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
                MembershipCondition(shortcut="PO", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="PO", role=TeamMembership.Role.DEPUTY_1),
            },
            permissions=default_permissions,
            table_column=COL_PO,
        ),
        AuthGroupConfig(
            name="KoKs",
            bound_roles={
                MembershipCondition(
                    type=Team.Type.KOKS, role=TeamMembership.Role.MEMBER
                )
            },
            permissions=(
                default_permissions
                + elections_permissions
                + profiles_permisions
                + [
                    "add_paperapplication",
                    "change_membershipapplication",
                ]
            ),
            table_column=COL_KOKS,
            can_be_limited_by_region=True,
        ),
        AuthGroupConfig(
            name="Člen PKS",
            bound_roles={
                MembershipCondition(type=Team.Type.PKS, role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    type=Team.Type.PKS, role=TeamMembership.Role.DEPUTY_1
                ),
                MembershipCondition(
                    type=Team.Type.PKS, role=TeamMembership.Role.DEPUTY_2
                ),
                MembershipCondition(
                    type=Team.Type.PKS, role=TeamMembership.Role.DEPUTY_3
                ),
                MembershipCondition(
                    type=Team.Type.PKS, role=TeamMembership.Role.DEPUTY_4
                ),
            },
            permissions=(
                default_permissions
                + elections_permissions
                + profiles_permisions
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
                MembershipCondition(type=Team.Type.PMS, role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    type=Team.Type.PMS, role=TeamMembership.Role.DEPUTY_1
                ),
                MembershipCondition(
                    type=Team.Type.PMS, role=TeamMembership.Role.DEPUTY_2
                ),
                MembershipCondition(
                    type=Team.Type.PMS, role=TeamMembership.Role.DEPUTY_3
                ),
                MembershipCondition(
                    type=Team.Type.PMS, role=TeamMembership.Role.DEPUTY_4
                ),
            },
            permissions=(
                default_permissions
                + elections_permissions
                + profiles_permisions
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
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.DEPUTY_1),
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.MEMBER),
            },
            permissions=default_permissions,
            table_column=COL_KK,
        ),
        AuthGroupConfig(
            name="Člen RV",
            bound_roles={
                MembershipCondition(
                    shortcut="RV", role=TeamMembership.Role.CF_REPRESENTATIVE
                ),
                MembershipCondition(
                    shortcut="RV", role=TeamMembership.Role.KF_REPRESENTATIVE
                ),
            },
            permissions=["view_comment"],
            table_column=COL_RV,
            requires_nda=False,
        ),
        AuthGroupConfig(
            name="Člen CVŠ",
            bound_roles={
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.MEMBER),
            },
            permissions=["view_comment"],
            table_column=COL_CVS,
            requires_nda=False,
        ),
    )
}


def has_change_permission(user, obj, team):
    if not user.is_staff:
        return False

    model = obj.__class__

    gconfig = user.get_active_group_config()
    can_change = bool(gconfig.get_editable_fields(model))

    if can_change and model in MODEL_CHANGE_RESTRICTIONS:

        if gconfig.limit_change_by_region(model):
            regions = user.get_active_regions()
            return team in regions or team.region in regions

        if gconfig.limit_change_by_region_only(model):
            regions = user.get_active_regions()
            return team in regions

        if gconfig.limit_change_by_district(model):
            districts = user.get_active_districts()
            return team in districts

    return can_change


class ModelPermissionsMixin:
    """
    Mixin for permissions based on rows. Must be used as first parent class
    before ModelAdmin.
    """

    def get_team_for_restrictions(self, obj):
        return obj.team

    def has_module_permission(self, request):
        return self.has_view_permission(request)

    def has_view_permission(self, request, obj=None):
        if not request.user.is_staff:
            return False

        gconfig = request.user.get_active_group_config()
        return bool(gconfig.get_fields(self.model))

    def has_change_permission(self, request, obj=None):
        if not request.user.is_staff:
            return False

        gconfig = request.user.get_active_group_config()
        can_change = bool(gconfig.get_editable_fields(self.model))

        if obj:
            team = self.get_team_for_restrictions(obj)
            can_change = has_change_permission(request.user, obj, team)

        return can_change

    def get_readonly_fields(self, request, obj=None):
        gconfig = request.user.get_active_group_config()
        return gconfig.get_readonly_fields(self.model)
