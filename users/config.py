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
from comments.models import Comment, DatedNote
from elections.models import Candidate, CandidatesList, Election, ElectionParty
from messaging.models import Message, VotingMessage
from notifications.models import Notification
from organization.config import MembershipCondition
from organization.models import (
    Group,
    GroupConfig,
    GroupMembership,
    Team,
    TeamMembership,
)
from payments.models import Payment
from people.models import (
    MemberProxy,
    NewPersonProxy,
    Person,
    PersonConsentLog,
    PersonContactsProxy,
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
COL_ST = 10  # správce týmu
COL_MAIL = 11  # rozesílači mimořádného emailu

# fmt: off

person_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "age":                          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "applying_first_time":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "birth_date":                   (R,  R,  W,  R,  R,  R,  _,  _,  _,  _,  _,  _),
    "citizenship":                  (R,  R,  W,  R,  _,  _,  _,  _,  _,  _,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_address_city":         (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "contact_address_is_same":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_address_name":         (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "contact_address_street":       (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "contact_address_visibility":   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_address_zip":          (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "contact_by_koks":              (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_for_donations":        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_email":                (_,  _,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "contact_email_link":           (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "contact_email_visibility":     (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "criminal_record":              (R,  _,  R,  _,  _,  _,  R,  R,  _,  _,  _,  _),
    "databox_id":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "databox_id_visibility":        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "dated_note":                   (R,  R,  W,  R,  R,  W,  W,  W,  _,  _,  _,  _),
    "degree_after_name":            (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "degree_before_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "display_first_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "display_last_name":            (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "forum_id":                     (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "gender":                       (R,  R,  W,  R,  _,  _,  _,  _,  _,  _,  _,  _),
    "guest_team_info":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "has_nda":                      (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "has_zulip":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "history_change_reason":        (_,  W,  W,  _,  W,  W,  W,  W,  _,  _,  _,  _),
    "home_team_info":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "interest_tags":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "interest_tags_alt":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_active":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_display_name_approved":     (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_membership_banned":         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_membership_banned_alt":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_supporter_banned":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_supporter_banned_alt":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "keycloak_id":                  (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "keycloak_id_link":             (_,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "last_payment":                 (R,  W,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "mailtrain_id":                 (_,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "codimd_id":                    (_,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "nalodeni_db_id":               (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "nalodeni_link":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "nalodeni_tags":                (R,  W,  W,  R,  W,  W,  R,  R,  _,  _,  _,  _),
    "nalodeni_tags_alt":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "next_payment":                 (R,  W,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "note":                         (R,  W,  W,  R,  W,  W,  W,  W,  _,  _,  _,  _),
    "occupation":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "official_first_name":          (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "official_last_name":           (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "official_sex":                 (R,  R,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "past_political_membership":    (R,  R,  R,  _,  _,  _,  R,  R,  _,  _,  _,  _),
    "permanent_address_city":       (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "permanent_address_name":       (R,  R,  W,  R,  _,  W,  R,  R,  _,  _,  _,  _),
    "permanent_address_street":     (R,  R,  W,  R,  _,  W,  R,  R,  _,  _,  _,  _),
    "permanent_address_zip":        (R,  R,  W,  R,  _,  W,  R,  R,  _,  _,  _,  _),
    "phone":                        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "phone_visibility":             (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "problem_tags":                 (R,  W,  W,  W,  W,  W,  W,  W,  _,  _,  _,  _),
    "redmine_id":                   (_,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "registration_email":           (R,  W,  W,  R,  _,  _,  _,  _,  _,  _,  _,  _),
    "registration_email_link":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "registration_referer":         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "skill_tags":                   (R,  R,  W,  R,  R,  W,  R,  R,  _,  _,  _,  _),
    "skill_tags_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "sms_for_cf":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "sms_info":                     (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "sms_voting":                   (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "system_tags":                  (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "username":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "zulip_id":                     (_,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
}

person_event_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "date":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "event":                        (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_auto":                      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "set_by":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
}

paper_application_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "scan_file":                    (R,  R,  W,  W,  W,  W,  W,  W,  _,  _,  _,  _),
    "is_in_archive":                (R,  R,  W,  W,  R,  R,  R,  R,  _,  _,  _,  _),
    "status":                       (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "person":                       (R,  R,  W,  W,  W,  W,  W,  W,  _,  _,  _,  _),
}

membership_application_field_persmissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "acceptation_link":             (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "acceptation_url":              (_,  _,  W,  _,  _,  _,  W,  W,  _,  _,  _,  _),
    "applying_first_time":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "approved_by":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "changed_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "confirmed_by":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "created_by":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "criminal_record":              (R,  _,  R,  _,  _,  _,  R,  R,  _,  _,  _,  _),
    "deactivation_link":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "has_been_expulsed":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "has_payment":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_approved_with_link":        (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_confirmed_with_link":       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_verified":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "payment_note":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "payment_ss":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "payment_vs":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "paper_application_status":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "past_political_membership":    (R,  R,  R,  _,  _,  _,  R,  R,  _,  _,  _,  _),
    "permanent_address":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "redmine_issue_link":           (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "redmine_issue_link_short":     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "redmine_issue_url":            (_,  _,  W,  _,  _,  W,  W,  W,  _,  _,  _,  _),
    "rejection_reason":             (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "team_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "team_name_with_change":        (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
}

payment_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "account_name":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "account_number":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "account_number_full":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "amount":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "amount_with_currency":         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "bank_code":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "bank_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "bic":                          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "colored_status":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "comment":                      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "constant_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "created_at":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "currency":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "date":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "executor":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "history_change_reason":        (_,  _,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "instruction_id":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "is_paired_automatically":      (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "note":                         (R,  R,  W,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "person":                       (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "recipient_message":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "reference":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "specific_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "specification":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "transaction_id":               (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "type":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "user_identification":          (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
    "variable_symbol":              (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  _,  _),
}

candidate_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "affiliation":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "age":                          (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "birth_date":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "birth_date_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "candidates_list":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "comments":                     (R,  R,  W,  R,  R,  W,  W,  W,  W,  R,  _,  _),
    "conditions_info":              (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "decision_url":                 (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "decision_url_link":            (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "declaration_file":             (R,  R,  W,  _,  _,  W,  W,  W,  R,  _,  _,  _),
    "declaration_pdf_link":         (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "degree_after_name":            (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "degree_before_name":           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "email":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "extra_file":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "first_name":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "full_name":                    (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_cv":                       (R,  R,  R,  R,  R,  R,  R,  R,  W,  R,  _,  _),
    "has_cv_icon":                  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_official_sex":             (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_photo":                    (R,  R,  R,  R,  R,  R,  R,  R,  W,  R,  _,  _),
    "has_photo_icon":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "has_signed_declaration":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "is_decision_ok":               (R,  R,  R,  R,  R,  R,  R,  R,  W,  R,  _,  _),
    "is_declaration_file_ok":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "is_declaration_handed_in":     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "is_member_or_supporter_icon":  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "last_name":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "meets_the_conditions":         (R,  R,  R,  R,  R,  R,  R,  R,  W,  R,  _,  _),
    "nominated_by":                 (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "number":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "occupation":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "occupation_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "official_sex":                 (R,  R,  W,  _,  _,  W,  W,  W,  R,  _,  _,  _),
    "official_sex_alt":             (R,  R,  R,  _,  _,  R,  R,  R,  R,  _,  _,  _),
    "permanent_address":            (R,  R,  W,  _,  _,  W,  W,  W,  _,  _,  _,  _),
    "person":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "person_email":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "person_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "person_phone":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "phone":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "position":                     (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "profile_url":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "profile_url_link":             (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "residence":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "residence_alt":                (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "status":                       (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "we_have_declaration":          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
}

candidates_list_field_permissions = {
    # field,                           KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "agent":                          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_address":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_databox_id":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_email":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_first_name":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_info":                     (R,  R,  R,  _,  _,  R,  R,  R,  _,  _,  _,  _),
    "agent_last_name":                (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_phone":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute":               (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_address":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_databox_id":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_email":         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_first_name":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_info":          (R,  R,  R,  _,  _,  R,  R,  R,  _,  _,  _,  _),
    "agent_substitute_last_name":     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "agent_substitute_phone":         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "candidates_count":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "comments":                       (R,  R,  W,  R,  R,  W,  W,  W,  W,  R,  _,  _),
    "contract_file":                  (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "contract_ratification_url":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "contract_ratification_url_link": (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "elected_num":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "election":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "extended_head_num":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "is_frozen":                      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "is_handed_in":                   (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "location":                       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "municipality_address_city":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "municipality_address_name":      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "municipality_address_street":    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "municipality_address_zip":       (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "municipality_verification_file": (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "official_location":              (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "parties":                        (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "places":                         (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "program_url":                    (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "program_url_link":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "substitutes_num":                (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "team":                           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "team_name":                      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "title":                          (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "type":                           (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "type_short":                     (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
}

election_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "announced_date":               (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "candidate_cancel_deadline":    (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "candidates_deadline":          (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "coalition_intention_deadline": (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "coalition_signing_deadline":   (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "common_program_url":           (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "common_program_url_link":      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "first_round_end":              (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "first_round_start":            (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_actual":                    (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_declaration_ready":         (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "our_candidates_deadline":      (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "our_ovk_deadline":             (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "ovk_deadline":                 (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "primary_elections_deadline":   (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "second_round_end":             (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "second_round_start":           (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "type":                         (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "year":                         (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
}

election_party_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "is_blocked":                   (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_blocked_alt":               (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_terminated":                (R,  R,  W,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "is_terminated_alt":            (R,  R,  R,  R,  R,  R,  R,  R,  R,  R,  _,  _),
    "mvcr_id":                      (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "name":                         (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
    "shortcut":                     (R,  R,  W,  R,  R,  W,  W,  W,  R,  R,  _,  _),
}

profile_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "calendar_ical_url":            (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "calendar_url":                 (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "changed_at":                   (R,  R,  R,  _,  R,  R,  R,  R,  _,  _,  _,  _),
    "directory_url_link":           (R,  R,  R,  _,  R,  R,  R,  R,  _,  _,  _,  _),
    "email":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "facebook_url":                 (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "flickr_url":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "instagram_url":                (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "kind":                         (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "mastodon_url":                 (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "person":                       (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "person_link":                  (R,  R,  R,  _,  R,  R,  R,  R,  _,  _,  _,  _),
    "phone":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "photo":                        (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "text_long":                    (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "text_short":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "tiktok_url":                   (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "twitter_url":                  (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "web_url":                      (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
    "youtube_url":                  (R,  R,  W,  _,  R,  W,  W,  W,  _,  _,  _,  _),
}

group_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "config":                       (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "config_link":                  (R,  R,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "forum_id":                     (_,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "management":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "members_count":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "name":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "note":                         (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "redmine_id":                   (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "redmine_link":                 (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "rejman_code":                  (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "shortcut":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "sync_to_forum":                (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "sync_to_keycloak":             (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "sync_to_nextcloud":            (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "sync_to_redmine":              (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "sync_status":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "team":                         (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "team_link":                    (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "voting":                       (R,  W,  W,  R,  R,  R,  R,  R,  _,  _,  R,  _),
}

group_config_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "bound_roles_alt":              (R,  R,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "bound_roles_json":             (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "forum_priority":               (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "management":                   (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "name":                         (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "name_format":                  (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "precondition_roles_alt":       (R,  R,  R,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "precondition_roles_json":      (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "shortcut_part":                (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "team_type":                    (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "voting":                       (R,  W,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _),
}

team_field_permissions = {
    # field,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    "calendar_ical_url":            (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "calendar_url":                 (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "contact_email":                (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "documents_json":               (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "documents_json_alt":           (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "established":                  (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "forum_link":                   (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "forum_url":                    (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "history_change_reason":        (_,  W,  W,  _,  _,  W,  W,  W,  _,  _,  W,  _),
    "is_terminated":                (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "is_terminated_alt":            (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "jurisdiction":                 (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "level":                        (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "mailtrain_list_id":            (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "members_count":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "nalodeni_newsletter_id":       (_,  W,  _,  _,  _,  _,  _,  _,  _,  _,  _,  _),
    "name":                         (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "nextcloud_url":                (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "note":                         (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "parent":                       (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "parent_link":                  (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "shortcut":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "shortcut_part":                (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "terminated":                   (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "type":                         (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "web_link":                     (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "web_url":                      (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "zulip_id":                     (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
    "zulip_id_link":                (R,  R,  R,  R,  R,  R,  R,  R,  _,  _,  R,  _),
    "zulip_internal_url":           (R,  W,  W,  R,  R,  W,  W,  W,  _,  _,  W,  _),
}

# fmt: on

MODEL_PERMISSIONS = {
    Candidate: candidate_field_permissions,
    CandidatesList: candidates_list_field_permissions,
    Election: election_field_permissions,
    ElectionParty: election_party_field_permissions,
    Group: group_field_permissions,
    GroupConfig: group_config_field_permissions,
    MemberProxy: person_field_permissions,
    MembershipApplication: membership_application_field_persmissions,
    NewPersonProxy: person_field_permissions,
    PaperApplication: paper_application_field_persmissions,
    Payment: payment_field_permissions,
    Person: person_field_permissions,
    PersonContactsProxy: person_field_permissions,
    PersonEvent: person_event_field_persmissions,
    Profile: profile_field_permissions,
    SupporterProxy: person_field_permissions,
    Team: team_field_permissions,
}

###############################################################################
# Standardní Django auth permissions

default_permissions = [
    "view_person",
    "change_person",
    "view_memberproxy",
    "change_memberproxy",
    "view_newpersonproxy",
    "change_newpersonproxy",
    "view_supporterproxy",
    "change_supporterproxy",
    "view_personcontactsproxy",
    "change_personcontactsproxy",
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
    "view_datednote",
    "view_emailtemplate",
    "view_message",
    "view_votingmessage",
    "view_smscounter",
    "view_interesttag",
    "view_skilltag",
    "view_nalodenitag",
]

teams_persmissions = [
    "change_team",
    "add_teammembership",
    "change_teammembership",
    "delete_teammembership",
]

teams_admin_persmissions = [
    "change_team",
    "add_teammembership",
    "change_teammembership",
    "delete_teammembership",
    "add_team",
    "view_group",
    "view_groupmembership",
    "view_groupmembershiplog",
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

email_account_permissions = [
    "add_emailaccount",
    "view_emailaccount",
    "change_emailaccount",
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

dated_note_permisions = [
    "add_datednote",
]

interest_skill_tag_permisions = [
    "add_interesttag",
    "change_interesttag",
    "delete_interesttag",
    "add_skilltag",
    "change_skilltag",
    "delete_skilltag",
]

nalodeni_tag_permisions = [
    "add_nalodenitag",
    "change_nalodenitag",
    "delete_nalodenitag",
]

deactivate_applications_permissions = [
    "deactivate_verificationapplication",
    "deactivate_supporterapplication",
    "deactivate_membershipapplication",
]

person_action_log_permissions = [
    "view_personactionlog",
]

person_consent_log_permissions = [
    "view_personconsentlog",
]

message_permissions = [
    "add_message",
    "change_message",
    "delete_message",
    "add_messagetemplate",
    "view_messagetemplate",
    "change_messagetemplate",
    "delete_messagetemplate",
]

voting_message_permissions = [
    "add_votingmessage",
    "change_votingmessage",
    "delete_votingmessage",
]

sms_counter_permissions = [
    "add_smscounter",
    "change_smscounter",
    "delete_smscounter",
]

username_lock_permissions = [
    "add_usernamelock",
    "change_usernamelock",
    "delete_usernamelock",
    "view_usernamelock",
]

django_celery_results_permissions = [
    "view_taskresult",
    "view_groupresult",
    "view_chordcounter",
]

django_celery_beat_permissions = [
    "add_clockedschedule",
    "change_clockedschedule",
    "delete_clockedschedule",
    "view_clockedschedule",
    "add_crontabschedule",
    "change_crontabschedule",
    "delete_crontabschedule",
    "view_crontabschedule",
    "add_intervalschedule",
    "change_intervalschedule",
    "delete_intervalschedule",
    "view_intervalschedule",
    "add_periodictask",
    "change_periodictask",
    "delete_periodictask",
    "view_periodictask",
    "add_periodictasks",
    "change_periodictasks",
    "delete_periodictasks",
    "view_periodictasks",
    "add_solarschedule",
    "change_solarschedule",
    "delete_solarschedule",
    "view_solarschedule",
]

###############################################################################
# Tabulky omezení přístupu k datům v rámci modelů

A = "all"
RA = "region_all"  # KS a podřízená MS
RO = "region_only"  # KS jen nezařazení do MS
DA = "district_all"

# fmt: off

MODEL_VIEW_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    Candidate:                      (A,  A,  A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    CandidatesList:                 (A,  A,  A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    Comment:                        (A,  A,  A,  A,  A,  A,  A,  A,  A,  A,  _,  _),
    DatedNote:                      (A,  A,  A,  A,  A,  A,  RA, DA, _,  _,  _,  _),
    Group:                          (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  A,  _),
    GroupMembership:                (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  A,  _),
    MembershipApplication:          (A,  A,  A,  A,  A,  A,  RA, RA, _,  _,  _,  _),
    Message:                        (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  _,  A),
    Notification:                   (A,  A,  A,  A,  A,  RA, RA, DA, _,  _,  _,  _),
    PaperApplication:               (A,  A,  A,  A,  A,  RA, RA, DA, _,  _,  _,  _),
    Payment:                        (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  _,  _),
    Person:                         (A,  A,  A,  A,  A,  A,  RA, DA, _,  _,  _,  _),
    PersonEvent:                    (A,  A,  A,  A,  A,  A,  RA, DA, _,  _,  _,  _),
    PersonConsentLog:               (A,  A,  A,  A,  A,  A,  RA, DA, _,  _,  _,  _),
    Profile:                        (A,  A,  A,  _,  A,  A,  RA, DA, _,  _,  _,  _),
    SupporterApplication:           (A,  A,  A,  A,  A,  A,  RA, RA, _,  _,  _,  _),
    Team:                           (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  A,  _),
    TeamMembership:                 (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  A,  _),
    VerificationApplication:        (A,  A,  A,  A,  A,  A,  RA, RA, _,  _,  _,  _),
    VotingMessage:                  (A,  A,  A,  A,  A,  A,  A,  A,  _,  _,  _,  A),
}

MODEL_VIEW_RESTRICTIONS[MemberProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[NewPersonProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[PersonContactsProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[SupporterProxy] = MODEL_VIEW_RESTRICTIONS[Person]
MODEL_VIEW_RESTRICTIONS[PersonEventSyncProxy] = MODEL_VIEW_RESTRICTIONS[PersonEvent]

MODEL_CHANGE_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    Candidate:                      (_,  _,  A,  _,  _,  RA, RA, DA, A,  _,  _,  _),
    CandidatesList:                 (_,  _,  A,  _,  _,  RA, RA, DA, A,  _,  _,  _),
    MembershipApplication:          (_,  _,  A,  _,  _,  RA, RO, DA, _,  _,  _,  _),
}

MODEL_PROCESS_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    MembershipApplication:          (_,  _,  A,  _,  _,  RA, RO, DA, _,  _,  _,  _),
    SupporterApplication:           (_,  _,  A,  _,  _,  _,  RO, DA, _,  _,  _,  _),
    VerificationApplication:        (_,  _,  A,  _,  A,  A,  RA, RA, _,  _,  _,  _),
}

MODEL_DEACTIVATE_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    MembershipApplication:          (_,  _,  A,  _,  _,  RA, RO, DA, _,  _,  _,  _),
    SupporterApplication:           (_,  _,  A,  _,  _,  RA, RO, DA, _,  _,  _,  _),
    VerificationApplication:        (_,  _,  A,  _,  _,  RA, RA, RA, _,  _,  _,  _),
}

MODEL_MESSAGING_RESTRICTIONS = {
    # model,                         KK, TO, AO, KaS,PO, KoK,PKS,PMS,RV, CVS,ST ,MAIL
    Person:                         (_,  _,  A,  _,  _,  RA, RA, DA, _,  _,  _,  _),
    Team:                           (_,  _,  A,  _,  _,  RA, RA, DA, _,  _,  _,  _),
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
    limit_deactivation_by_region = partialmethod(
        limit_by, MODEL_DEACTIVATE_RESTRICTIONS, RA
    )
    limit_deactivation_by_region_only = partialmethod(
        limit_by, MODEL_DEACTIVATE_RESTRICTIONS, RO
    )
    limit_deactivation_by_district = partialmethod(
        limit_by, MODEL_DEACTIVATE_RESTRICTIONS, DA
    )
    limit_messaging_by_region = partialmethod(
        limit_by, MODEL_MESSAGING_RESTRICTIONS, RA
    )
    limit_messaging_by_region_only = partialmethod(
        limit_by, MODEL_MESSAGING_RESTRICTIONS, RO
    )
    limit_messaging_by_district = partialmethod(
        limit_by, MODEL_MESSAGING_RESTRICTIONS, DA
    )


# skupina se identifikuje podle `name`, tak je neměň!!!
GROUP_NAME_ADMIN_TO = "Admin TO"
GROUP_NAME_ADMIN_AO = "Správce AO"
GROUP_NAME_ADMIN_PO = "Správce PO"
GROUP_NAME_ADMIN_TEAM = "Správce týmu"
GROUP_NAME_ADMIN_TEAM_ALL = "Správce všech týmů"
GROUP_NAME_PKS = "Člen PKS"
GROUP_NAME_PMS = "Člen PMS"
GROUP_NAME_KOKS = "KoKS"
GROUP_NAME_KK = "Člen KK"
GROUP_NAME_KAS = "Správce KaS"
GROUP_NAME_RV = "Člen RV"
GROUP_NAME_CVS = "Člen CVŠ"
GROUP_NAME_SENDER = "Rozesílač"

ADMIN_TEAM_TYPES_TEAM = (
    Team.Type.TEAM,
    Team.Type.KS_TEAM,
    Team.Type.MS_TEAM,
)
ADMIN_TEAM_ROLES_TEAM = (
    TeamMembership.Role.HEAD,
    TeamMembership.Role.DEPUTY_1,
    TeamMembership.Role.ASSISTANT,
)
ADMIN_TEAM_TYPES_CLUB = (
    Team.Type.CLUB,
    Team.Type.KS_CLUB,
    Team.Type.MS_CLUB,
)
ADMIN_TEAM_ROLES_CLUB = (
    TeamMembership.Role.HEAD,
    TeamMembership.Role.ASSISTANT,
)

AUTH_GROUPS = {
    gconfig.name: gconfig
    for gconfig in (
        AuthGroupConfig(
            name=GROUP_NAME_ADMIN_TO,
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
                + interest_skill_tag_permisions
                + nalodeni_tag_permisions
                + person_action_log_permissions
                + person_consent_log_permissions
                + email_account_permissions
                + username_lock_permissions
                + message_permissions
                + voting_message_permissions
                + django_celery_results_permissions
                + django_celery_beat_permissions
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
                    "add_mailtrainteamshare",
                    "view_mailtrainteamshare",
                    "delete_mailtrainteamshare",
                    "change_person_username",
                    "anonymize_person_in_systems",
                    "delete_person_from_systems",
                    "deactivate_person",
                    "add_emaildomain",
                    "view_emaildomain",
                    "change_emaildomain",
                    "delete_emaildomain",
                    "view_all_messages",
                    "send_sms_info",
                    "send_sms_for_cf",
                    "send_sms_voting",
                    "add_recipients_action",
                ]
            ),
            table_column=COL_TO,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_ADMIN_AO,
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
                + dated_note_permisions
                + deactivate_applications_permissions
                + person_action_log_permissions
                + person_consent_log_permissions
                + nalodeni_tag_permisions
                + message_permissions
                + voting_message_permissions
                + sms_counter_permissions
                + email_account_permissions
                + username_lock_permissions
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
                    "change_person_username",
                    "view_mailtrainteamshare",
                    "anonymize_person_in_systems",
                    "delete_person_from_systems",
                    "deactivate_person",
                    "view_all_messages",
                    "send_sms_info",
                    "send_sms_for_cf",
                    "send_sms_voting",
                    "edit_voting_message_templates",
                    "add_recipients_action",
                    "view_taskresult",
                ]
            ),
            table_column=COL_AO,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_ADMIN_TEAM_ALL,
            bound_roles={
                MembershipCondition(
                    shortcut="AO-admin-tymy", role=TeamMembership.Role.MEMBER
                ),
            },
            permissions=teams_admin_persmissions,
            table_column=COL_ST,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_ADMIN_TEAM,
            bound_roles={
                MembershipCondition(type=t, role=r)
                for t in ADMIN_TEAM_TYPES_TEAM
                for r in ADMIN_TEAM_ROLES_TEAM
            }
            | {
                MembershipCondition(type=t, role=r)
                for t in ADMIN_TEAM_TYPES_CLUB
                for r in ADMIN_TEAM_ROLES_CLUB
            },
            permissions=teams_admin_persmissions + message_permissions,
            table_column=COL_ST,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_KAS,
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
            name=GROUP_NAME_ADMIN_PO,
            bound_roles={
                MembershipCondition(shortcut="PO", role=TeamMembership.Role.HEAD),
                MembershipCondition(
                    shortcut="PO-admin", role=TeamMembership.Role.MEMBER
                ),
            },
            permissions=(
                default_permissions
                + dated_note_permisions
                + email_template_permissions
                + nalodeni_tag_permisions
                + message_permissions
                + interest_skill_tag_permisions
                + person_consent_log_permissions
                + [
                    "process_verification",
                    "send_sms_info",
                    "send_sms_for_cf",
                    "send_sms_voting",
                    "add_recipients_action",
                ]
            ),
            table_column=COL_PO,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_KOKS,
            bound_roles={
                MembershipCondition(
                    type=Team.Type.KOKS, role=TeamMembership.Role.MEMBER
                )
            },
            permissions=(
                default_permissions
                + elections_permissions
                + profiles_permisions
                + dated_note_permisions
                + deactivate_applications_permissions
                + nalodeni_tag_permisions
                + message_permissions
                + voting_message_permissions
                + person_consent_log_permissions
                + teams_admin_persmissions
                + [
                    "add_paperapplication",
                    "change_membershipapplication",
                    "process_verification",
                    "process_membership",
                    "deactivate_person",
                    "transfer_person_limited",
                    "send_sms_info",
                    "send_sms_voting",
                    "add_recipients_action",
                ]
            ),
            table_column=COL_KOKS,
            can_be_limited_by_region=True,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_PKS,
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
                + dated_note_permisions
                + deactivate_applications_permissions
                + message_permissions
                + voting_message_permissions
                + person_consent_log_permissions
                + teams_admin_persmissions
                + [
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "change_membershipapplication",
                    "add_paperapplication",
                    "transfer_person_limited",
                    "send_sms_info",
                    "send_sms_voting",
                ]
            ),
            table_column=COL_PKS,
            can_be_limited_by_region=True,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_PMS,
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
                + dated_note_permisions
                + deactivate_applications_permissions
                + message_permissions
                + voting_message_permissions
                + person_consent_log_permissions
                + teams_admin_persmissions
                + [
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "change_membershipapplication",
                    "add_paperapplication",
                    "transfer_person_limited",
                    "send_sms_info",
                    "send_sms_voting",
                ]
            ),
            table_column=COL_PMS,
            can_be_limited_by_region=True,
            can_be_limited_by_district=True,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_KK,
            bound_roles={
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.DEPUTY_1),
                MembershipCondition(shortcut="KK", role=TeamMembership.Role.MEMBER),
            },
            permissions=default_permissions
            + person_action_log_permissions
            + person_consent_log_permissions
            + [
                "view_groupconfig",
                "view_mailtrainteamshare",
                "view_all_messages",
            ],
            table_column=COL_KK,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_RV,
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
            name=GROUP_NAME_CVS,
            bound_roles={
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.MEMBER),
            },
            permissions=["view_comment"],
            table_column=COL_CVS,
            requires_nda=False,
        ),
        AuthGroupConfig(
            name=GROUP_NAME_SENDER,
            bound_roles={
                MembershipCondition(type=Team.Type.RP),
                MembershipCondition(
                    type=Team.Type.DEPARTMENT, role=TeamMembership.Role.HEAD
                ),
                MembershipCondition(
                    type=Team.Type.DEPARTMENT, role=TeamMembership.Role.DEPUTY_1
                ),
                MembershipCondition(
                    type=Team.Type.DEPARTMENT, role=TeamMembership.Role.ASSISTANT
                ),
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.HEAD),
                MembershipCondition(shortcut="CVS", role=TeamMembership.Role.ASSISTANT),
                MembershipCondition(shortcut="SnP", role=TeamMembership.Role.ASSISTANT),
                MembershipCondition(shortcut="RRT", role=TeamMembership.Role.ASSISTANT),
            },
            permissions=(
                message_permissions
                + voting_message_permissions
                + [
                    "view_message",
                    "view_smscounter",
                    "send_sms_info",
                    "send_sms_voting",
                ]
            ),
            table_column=COL_MAIL,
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
            if not team:
                return False

            regions = user.get_active_regions()
            return team in regions or team.region in regions

        if gconfig.limit_change_by_region_only(model):
            if not team:
                return False

            regions = user.get_active_regions()
            return team in regions

        if gconfig.limit_change_by_district(model):
            if not team:
                return False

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
