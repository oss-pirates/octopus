from dataclasses import dataclass

from organization.models import Team, TeamMembership


@dataclass(frozen=True)
class MembershipCondition:
    """Podmínka členství v týmu."""

    ANY = None

    role: str  # TeamMembership.role
    type: str = ANY  # Team.type
    shortcut: str = ANY  # Team.shortcut

    def __eq__(self, other):
        same_role = self.role == other.role

        if self.type is self.ANY or other.type is self.ANY:
            same_type = True
        else:
            same_type = self.type == other.type

        if self.shortcut is self.ANY or other.shortcut is self.ANY:
            same_shortcut = True
        else:
            same_shortcut = self.shortcut == other.shortcut

        return all((same_role, same_type, same_shortcut))


@dataclass(frozen=True)
class GroupConfig:
    """
    Konfigurace Django Group pro oprávnění.

    Skupina se identifikuje podle `name`, tak je neměň!!!
    """

    name: str  # Group.name
    permissions: list  # Group.permissions
    bound_roles: set  # {MembershipCondition(), ...}


GROUPS = (
    GroupConfig(
        name="Vedoucí TO",
        bound_roles={MembershipCondition(shortcut="TO", role=TeamMembership.HEAD)},
        permissions=[
            "view_person",
            "change_person",
            "view_memberproxy",
            "view_supporterproxy",
        ],
    ),
    GroupConfig(
        name="Vedoucí AO",
        bound_roles={MembershipCondition(shortcut="AO", role=TeamMembership.HEAD)},
        permissions=[
            "view_person",
        ],
    ),
    GroupConfig(
        name="KoKs",
        bound_roles={MembershipCondition(type=Team.KOKS, role=TeamMembership.MEMBER)},
        permissions=[
            "view_person",
        ],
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
        permissions=[
            "view_person",
        ],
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
        permissions=[
            "view_person",
        ],
    ),
)
