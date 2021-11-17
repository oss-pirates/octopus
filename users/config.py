from dataclasses import dataclass
from functools import reduce
from operator import or_

from django.db.models import Q

from applications.models import MembershipApplication, PaperApplication
from organization.models import Team, TeamMembership
from people.models import MemberProxy, Person, PersonEvent, SupporterProxy


@dataclass(frozen=True)
class MembershipCondition:
    """Podmínka členství v týmu."""

    ANY = None

    role: str  # TeamMembership.role
    type: str = ANY  # Team.type
    shortcut: str = ANY  # Team.shortcut

    def __eq__(self, other):
        same_role = self.role == other.role

        if (self.type is self.ANY and other.shortcut is self.ANY) or (
            self.shortcut is self.ANY and other.type is self.ANY
        ):
            raise ValueError(
                f"I'm not a wizard! Type and shortcut conditions mismatch for {self} and {other}"
            )

        if self.type is self.ANY or other.type is self.ANY:
            same_type = True
        else:
            same_type = self.type == other.type

        if self.shortcut is self.ANY or other.shortcut is self.ANY:
            same_shortcut = True
        else:
            same_shortcut = self.shortcut == other.shortcut

        return all((same_role, same_type, same_shortcut))

    def as_q(self):
        # tohle je hrozně cool!
        params = {"role": self.role}
        if self.type:
            params["team__type"] = self.type
        if self.shortcut:
            params["team__shortcut"] = self.shortcut
        return Q(**params)


def get_fields(table, column):
    return {t[0] for t in table if t[column] in (R, W)}


def get_readonly_fields(table, column):
    return {t[0] for t in table if t[column] == R}


@dataclass(frozen=True)
class GroupConfig:
    """
    Konfigurace Django Group pro oprávnění.

    Skupina se identifikuje podle `name`, tak je neměň!!!

    limit_by_region = filtruje lidi atd. dle region
    limit_by_district = filtruje lidi atd. dle distinct
    """

    name: str  # Group.name
    permissions: list  # Group.permissions
    bound_roles: set  # {MembershipCondition(), ...}
    table_column: int
    limit_by_region: bool = False
    limit_by_district: bool = False

    def __post_init__(self):
        if self.limit_by_region and self.limit_by_district:
            raise ValueError("Can't limit by both region and district.")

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
        if not self.limit_by_region:
            raise RuntimeError(
                "GroupConfig.get_user_regions() available only when limit_by_region=True."
            )
        cond = reduce(or_, (r.as_q() for r in self.bound_roles))
        memberships = user.person.teammembership_set.active().filter(cond)
        return Team.objects.filter(
            # podmínka pro KS -> KOKS
            Q(type=Team.KS, child__teammembership__in=memberships)
            # podmínka pro KS -> KF -> PKS
            | Q(type=Team.KS, child__child__teammembership__in=memberships)
        ).distinct()

    def get_user_districts(self, user):
        """
        Vrátí QuerySet uživatelových MS dle bound_roles a TeamMembership uživatele.
        """
        if not self.limit_by_district:
            raise RuntimeError(
                "GroupConfig.get_user_districts() available only when limit_by_district=True."
            )
        cond = reduce(or_, (r.as_q() for r in self.bound_roles))
        memberships = user.person.teammembership_set.active().filter(cond)
        return Team.objects.filter(
            # podmínka pro MS -> MF -> PMS
            type=Team.MS,
            child__child__teammembership__in=memberships,
        ).distinct()


###############################################################################
# Svaté tabulky oprávnění pro fieldy v modelech
#
# Fieldy jsou přímo z Model nebo z ModelAdmin (např. PeopleAdmin.forum_link)
# Co se ve skutečnosti zobrazí záleží taky na ModelAdmin.fieldsets

W = "write"
R = "read"
_ = "none"

COL_KK = 1
COL_TO = 2
COL_AO = 3
COL_KAS = 4
COL_PO = 5
COL_POS = 6

# fmt: off

person_row_permissions = (
    #                                               +KoKs
    # field,                        KK, TO, AO, KaS,PO, POS
    ("application_exists",          R,  R,  R,  R,  _,  _),
    ("applying_first_time",         R,  R,  R,  _,  _,  R),
    ("birth_date",                  R,  R,  W,  R,  R,  _),
    ("can_be_contacted",            R,  R,  W,  R,  R,  R),
    ("citizenship",                 R,  R,  W,  R,  _,  _),
    ("colored_status",              R,  R,  R,  R,  R,  R),
    ("contact_address_city",        R,  R,  W,  R,  R,  R),
    ("contact_address_is_same",     R,  R,  R,  R,  R,  R),
    ("contact_address_name",        R,  R,  W,  R,  R,  R),
    ("contact_address_street",      R,  R,  W,  R,  R,  R),
    ("contact_address_visibility",  R,  R,  W,  R,  R,  R),
    ("contact_address_zip",         R,  R,  W,  R,  R,  R),
    ("contact_email",               _,  _,  W,  _,  _,  _),
    ("contact_email_link",          R,  R,  R,  R,  R,  R),
    ("contact_email_visibility",    R,  R,  W,  R,  R,  R),
    ("criminal_record",             R,  R,  R,  _,  _,  R),
    ("databox_id",                  R,  R,  W,  R,  R,  R),
    ("databox_id_visibility",       R,  R,  W,  R,  R,  R),
    ("degree_after_name",           R,  R,  W,  R,  R,  R),
    ("degree_before_name",          R,  R,  W,  R,  R,  R),
    ("display_first_name",          R,  R,  W,  R,  R,  R),
    ("display_last_name",           R,  R,  W,  R,  R,  R),
    ("forum_id",                    _,  W,  _,  _,  _,  _),
    ("forum_link",                  R,  R,  R,  R,  R,  R),
    ("gender",                      R,  R,  W,  R,  _,  _),
    ("has_nda",                     R,  R,  W,  R,  R,  R),
    ("history_change_reason",       _,  W,  W,  _,  W,  W),
    ("is_display_name_approved",    R,  R,  W,  R,  R,  R),
    ("is_membership_banned",        R,  R,  R,  R,  R,  R),
    ("is_membership_banned_alt",    R,  R,  R,  R,  R,  R),
    ("is_supporter_banned",         R,  R,  R,  R,  R,  R),
    ("is_supporter_banned_alt",     R,  R,  R,  R,  R,  R),
    ("is_verified",                 R,  R,  R,  R,  R,  R),
    ("keycloak_id",                 _,  W,  _,  _,  _,  _),
    ("keycloak_id_link",            _,  R,  _,  _,  _,  _),
    ("knowledge",                   R,  R,  R,  R,  R,  R),
    ("last_payment",                R,  W,  R,  R,  R,  R),
    ("next_payment",                R,  W,  R,  R,  R,  R),
    ("note",                        R,  W,  W,  R,  W,  W),
    ("occupation",                  R,  R,  W,  R,  R,  R),
    ("official_first_name",         R,  R,  W,  R,  R,  R),
    ("official_last_name",          R,  R,  W,  R,  R,  R),
    ("official_sex",                R,  R,  W,  R,  _,  _),
    ("past_political_membership",   R,  R,  R,  _,  _,  R),
    ("people_db_id",                R,  R,  R,  R,  R,  _),
    ("permanent_address_city",      R,  R,  W,  R,  R,  R),
    ("permanent_address_name",      R,  R,  W,  R,  _,  _),
    ("permanent_address_street",    R,  R,  W,  R,  _,  _),
    ("permanent_address_zip",       R,  R,  W,  R,  _,  _),
    ("phone",                       R,  R,  W,  R,  R,  R),
    ("phone_visibility",            R,  R,  W,  R,  R,  R),
    ("problem_tags",                R,  W,  W,  W,  W,  W),
    ("system_tags",                 _,  W,  _,  _,  _,  _),
    ("registration_email",          R,  W,  W,  R,  _,  _),
    ("registration_email_link",     R,  R,  R,  R,  R,  R),
    ("sms_notifications",           R,  R,  W,  R,  R,  R),
    ("team_info",                   R,  R,  R,  R,  R,  R),
    ("username",                    R,  W,  W,  R,  R,  R),
    ("zulip_id",                    _,  R,  _,  _,  _,  _),
)

person_event_row_persmissions = (
    #                                               +KoKs
    # field,                        KK, TO, AO, KaS,PO, POS
    ("created_at",                  R,  R,  R,  R,  R,  R),
    ("date",                        R,  R,  W,  R,  R,  R),
    ("event",                       R,  R,  W,  R,  R,  R),
    ("is_auto",                     R,  R,  R,  R,  R,  R),
    ("note",                        R,  R,  W,  R,  R,  R),
    ("set_by",                      R,  R,  R,  R,  R,  R),
)

paper_application_row_persmissions = (
    #                                               +KoKs
    # field,                        KK, TO, AO, KaS,PO, POS
    ("created_at",                  R,  R,  R,  R,  R,  R),
    ("scan_file",                   R,  R,  W,  W,  W,  W),
    ("is_in_archive",               R,  R,  W,  W,  R,  R),
    ("status",                      R,  R,  W,  R,  R,  R),
    ("person",                      R,  R,  W,  W,  W,  W),
)

membership_application_row_persmissions = (
    #                                               +KoKs
    # field,                        KK, TO, AO, KaS,PO, POS
    ("acceptation_link",            R,  R,  R,  R,  R,  R),
    ("approved_by",                 R,  R,  R,  R,  R,  R),
    ("changed_at",                  R,  R,  R,  R,  R,  R),
    ("colored_status",              R,  R,  R,  R,  R,  R),
    ("confirmed_by",                R,  R,  R,  R,  R,  R),
    ("created_at",                  R,  R,  R,  R,  R,  R),
    ("created_by",                  R,  R,  R,  R,  R,  R),
    ("forum_link",                  R,  R,  R,  R,  R,  R),
    ("has_payment",                 R,  R,  R,  R,  R,  R),
    ("is_approved_with_link",       R,  R,  R,  R,  R,  R),
    ("is_confirmed_with_link",      R,  R,  R,  R,  R,  R),
    ("is_verified",                 R,  R,  R,  R,  R,  R),
    ("paper_application_status",    R,  R,  R,  R,  R,  R),
    ("person_link",                 R,  R,  R,  R,  R,  R),
    ("print_pdf_link",              R,  R,  R,  _,  R,  R),
    ("team_name",                   R,  R,  R,  R,  R,  R),
)

# fmt: on

MODEL_PERMISSIONS = {
    Person: person_row_permissions,
    MemberProxy: person_row_permissions,
    MembershipApplication: membership_application_row_persmissions,
    SupporterProxy: person_row_permissions,
    PersonEvent: person_event_row_persmissions,
    PaperApplication: paper_application_row_persmissions,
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
    "view_news",
]

teams_persmissions = [
    "change_team",
    "add_teammembership",
    "change_teammembership",
    "delete_teammembership",
]

email_template_permissions = [
    "add_emailtemplate",
    "change_emailtemplate",
]

notifications_permissions = [
    "view_notification",
]

news_permisions = [
    "add_news",
    "change_news",
    "delete_news",
]


###############################################################################
# Konfigurace Django Group pro oprávnění

# skupina se identifikuje podle `name`, tak je neměň!!!
GROUPS = {
    group.name: group
    for group in (
        GroupConfig(
            name="Admin TO",
            bound_roles={
                MembershipCondition(shortcut="TO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="TO admin", role=TeamMembership.MEMBER),
            },
            permissions=(
                default_permissions
                + teams_persmissions
                + email_template_permissions
                + notifications_permissions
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
        GroupConfig(
            name="Správce AO",
            bound_roles={
                MembershipCondition(shortcut="AO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="AO admin", role=TeamMembership.MEMBER),
            },
            permissions=(
                default_permissions
                + teams_persmissions
                + email_template_permissions
                + notifications_permissions
                + news_permisions
                + [
                    "add_personevent",
                    "process_verification",
                    "process_supporter",
                    "process_membership",
                    "confirm_membership",
                    "add_paperapplication",
                    "change_paperapplication",
                    "view_archived_paper_applications",
                    "view_personeventsyncproxy",
                    "transfer_person",
                    "add_team",
                    "can_pair_payments",
                    "approve_display_name",
                ]
            ),
            table_column=COL_AO,
        ),
        GroupConfig(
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
        GroupConfig(
            name="Správce PO",
            bound_roles={
                MembershipCondition(shortcut="PO", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="PO", role=TeamMembership.DEPUTY_1),
            },
            permissions=default_permissions + notifications_permissions,
            table_column=COL_PO,
        ),
        GroupConfig(
            name="KoKs",
            bound_roles={
                MembershipCondition(type=Team.KOKS, role=TeamMembership.MEMBER)
            },
            permissions=default_permissions + ["add_paperapplication"],
            table_column=COL_PO,
        ),
        GroupConfig(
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
                    "add_paperapplication",
                ]
            ),
            table_column=COL_POS,
            limit_by_region=True,
        ),
        GroupConfig(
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
                    "add_paperapplication",
                ]
            ),
            table_column=COL_POS,
            limit_by_district=True,
        ),
        GroupConfig(
            name="Člen KK",
            bound_roles={
                MembershipCondition(shortcut="KK", role=TeamMembership.HEAD),
                MembershipCondition(shortcut="KK", role=TeamMembership.DEPUTY_1),
                MembershipCondition(shortcut="KK", role=TeamMembership.MEMBER),
            },
            permissions=default_permissions + notifications_permissions,
            table_column=COL_KK,
        ),
    )
}
