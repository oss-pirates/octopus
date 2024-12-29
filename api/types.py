from datetime import date
from typing import List, Optional

import strawberry
import strawberry_django
from django.conf import settings
from django.db.models import QuerySet
from strawberry import relay
from strawberry.types.info import Info

from organization.models import Group, GroupMembership, Team, TeamMembership
from people.models import Person
from profiles.models import Profile

from .models import ApiToken

PersonStatus = strawberry.enum(Person.Status)
GroupManagement = strawberry.enum(Group.Management)
ProfileKind = strawberry.enum(Profile.Kind)
TeamLevel = strawberry.enum(Team.Level)
TeamTypeEnum = strawberry.enum(Team.Type)
TeamMembershipRole = strawberry.enum(TeamMembership.Role)


@strawberry_django.filter(Person, lookups=True)
class PersonFilter:
    username: strawberry.auto
    keycloak_id: strawberry.auto
    status: Optional[PersonStatus]
    status_in: Optional[List[PersonStatus]]
    search: Optional[str]

    def filter_search(self, queryset: QuerySet[Person]) -> QuerySet[Person]:
        return queryset.search(self.search)

    def filter_status_in(self, queryset: QuerySet[Person]) -> QuerySet[Person]:
        return queryset.filter(status__in=self.status_in)


@strawberry_django.type(Person, filters=PersonFilter)
class PersonType(relay.Node):
    status: strawberry.auto
    username: strawberry.auto
    keycloak_id: strawberry.auto
    group_memberships: Optional[List["GroupMembershipType"]]

    @strawberry_django.field(only=["status", "is_verified"])
    def is_verified(self, root: Person, info: Info) -> Optional[bool]:
        return root.is_verified if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "official_first_name"])
    def official_first_name(self, root: Person, info: Info) -> Optional[str]:
        return root.official_first_name if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "official_last_name"])
    def official_last_name(self, root: Person, info: Info) -> Optional[str]:
        return root.official_last_name if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "degree_before_name"])
    def degree_before_name(self, root: Person, info: Info) -> Optional[str]:
        return root.degree_before_name if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "degree_after_name"])
    def degree_after_name(self, root: Person, info: Info) -> Optional[str]:
        return root.degree_after_name if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "display_first_name"])
    def display_first_name(self, root: Person, info: Info) -> Optional[str]:
        return root.display_first_name if root.is_visible_in_directory else None

    @strawberry_django.field(only=["status", "display_last_name"])
    def display_last_name(self, root: Person, info: Info) -> Optional[str]:
        return root.display_last_name if root.is_visible_in_directory else None

    @strawberry_django.field(
        only=[
            "status",
            "degree_before_name",
            "official_first_name",
            "official_last_name",
            "degree_after_name",
        ]
    )
    def official_name(self, root: Person, info: Info) -> Optional[str]:
        return root.official_name if root.is_visible_in_directory else None

    @strawberry_django.field(
        only=[
            "status",
            "official_first_name",
            "official_last_name",
            "display_first_name",
            "display_last_name",
            "is_display_name_approved",
        ]
    )
    def display_name(self, root: Person, info: Info) -> Optional[str]:
        return root.display_name if root.is_visible_in_directory else None

    @strawberry_django.field(
        only=["registration_email", "contact_email", "username_clean", "status"]
    )
    def email(self, root: Person, info: Info) -> Optional[str]:
        if ApiToken.PERSON_EMAIL in info.context.request.auth_scopes:
            return root.first_available_email
        return None

    @strawberry_django.field(only=["status"])
    def profile_photo(self, root: Person, info: Info) -> Optional[str]:
        if root.is_visible_in_directory and root.profile_photo:
            return f"{settings.DIRECTORY_URL}/media/{root.profile_photo}"
        return None

    @strawberry_django.field(only=["id"])
    def profiles(self, root: Person, info: Info) -> Optional[List["ProfileType"]]:
        return root.profile_set.live()

    @classmethod
    def get_queryset(cls, queryset: QuerySet[Person], info: Info) -> QuerySet[Person]:
        return queryset.active()


@strawberry_django.type(GroupMembership)
class GroupMembershipType(relay.Node):
    person: PersonType
    group: "GroupType"
    is_auto: strawberry.auto


@strawberry_django.filter(Group, lookups=True)
class GroupFilter:
    name: strawberry.auto
    shortcut: strawberry.auto
    management: Optional[GroupManagement]
    voting: strawberry.auto


@strawberry_django.type(Group, filters=GroupFilter)
class GroupType(relay.Node):
    name: strawberry.auto
    shortcut: strawberry.auto
    management: strawberry.auto
    voting: strawberry.auto
    forum_id: strawberry.auto
    memberships: Optional[List[GroupMembershipType]]

    @strawberry_django.field(only=["rejman_code"])
    def rejman_code(self, root: Group, info: Info) -> Optional[str]:
        if ApiToken.GROUP_REJMAN_CODE in info.context.request.auth_scopes:
            return root.rejman_code
        return None


@strawberry_django.filter(Profile, lookups=True)
class ProfileFilter:
    person: strawberry.auto
    kind: Optional[ProfileKind]


@strawberry_django.type(Profile, filters=ProfileFilter)
class ProfileType(relay.Node):
    person: PersonType
    kind: strawberry.auto
    email: strawberry.auto
    phone: strawberry.auto
    web_url: strawberry.auto
    facebook_url: strawberry.auto
    twitter_url: strawberry.auto
    instagram_url: strawberry.auto
    youtube_url: strawberry.auto
    flickr_url: strawberry.auto
    tiktok_url: strawberry.auto
    mastodon_url: strawberry.auto
    text_short: strawberry.auto
    text_long: Optional[str]
    calendar_url: strawberry.auto
    calendar_ical_url: strawberry.auto

    @strawberry_django.field(only=["id"])
    def url(self, root: Profile, info: Info) -> Optional[str]:
        return root.directory_url

    @strawberry_django.field(only=["photo"])
    def photo(self, root: Profile, info: Info) -> Optional[str]:
        return root.photo_url

    @classmethod
    def get_queryset(cls, queryset: QuerySet[Profile], info: Info) -> QuerySet[Profile]:
        return queryset.live()


@strawberry_django.filter(TeamMembership, lookups=True)
class TeamMembershipFilter:
    role: Optional[TeamMembershipRole]
    is_suspended: strawberry.auto
    is_active: Optional[bool]
    active_at: Optional[date]
    include_inactive: Optional[bool] = False

    def filter_include_inactive(
        self, queryset: QuerySet[TeamMembership]
    ) -> QuerySet[TeamMembership]:
        if self.include_inactive is True:
            return queryset
        return queryset.active()

    def filter_is_active(
        self, queryset: QuerySet[TeamMembership]
    ) -> QuerySet[TeamMembership]:
        if self.is_active is True:
            return queryset.active()
        return queryset.not_active()

    def filter_active_at(
        self, queryset: QuerySet[TeamMembership]
    ) -> QuerySet[TeamMembership]:
        return queryset.active(when=self.active_at)


@strawberry_django.type(TeamMembership, filters=TeamMembershipFilter)
class TeamMembershipType(relay.Node):
    person: Optional[PersonType]
    team: "TeamType"
    role: strawberry.auto
    is_suspended: strawberry.auto
    started_at: strawberry.auto
    ended_at: strawberry.auto
    expected_end_at: strawberry.auto
    role_order: strawberry.auto

    @strawberry_django.field(only=["started_at", "ended_at"])
    def is_active(self, root: TeamMembership, info: Info) -> Optional[bool]:
        return root.is_active

    @strawberry_django.field(only=["role"], select_related=["team", "person"])
    def role_display(self, root: TeamMembership, info: Info) -> Optional[str]:
        return root.get_role_display()


@strawberry_django.filter(Team, lookups=True)
class TeamFilter:
    name: strawberry.auto
    shortcut: strawberry.auto
    type: Optional[TeamTypeEnum]
    is_terminated: strawberry.auto
    include_terminated: Optional[bool] = False

    def filter_include_terminated(self, queryset: QuerySet[Team]) -> QuerySet[Team]:
        if self.include_terminated is True:
            return queryset
        return queryset.live()


@strawberry_django.type(Team, filters=TeamFilter)
class TeamType(relay.Node):
    parent: Optional["TeamType"]
    type: strawberry.auto
    level: strawberry.auto
    name: strawberry.auto
    shortcut: strawberry.auto
    is_terminated: strawberry.auto
    established: strawberry.auto
    jurisdiction: strawberry.auto
    zulip_internal_url: strawberry.auto
    forum_url: strawberry.auto
    web_url: strawberry.auto
    calendar_url: strawberry.auto
    calendar_ical_url: strawberry.auto
    contact_email: strawberry.auto
    nextcloud_url: strawberry.auto

    @strawberry_django.field
    def children(
        self,
        root: Team,
        info: Info,
        filters: TeamFilter | None = strawberry.UNSET,
    ) -> List["TeamType"]:
        # TeamFilter has default `include_terminated = False`. When filter is
        # not set, we have to mimic this defaut behavior.
        qs = self.children.all()
        if filters is not strawberry.UNSET:
            return strawberry_django.filters.apply(filters, qs, info)
        return qs.live()

    @strawberry_django.field
    def memberships(
        self,
        root: Team,
        info: Info,
        filters: TeamMembershipFilter | None = strawberry.UNSET,
    ) -> List[TeamMembershipType]:
        # TeamMembershipFilter has default `include_inactive = False`. When
        # filter is not set, we have to mimic this defaut behavior.
        qs = self.memberships.all()
        if filters is not strawberry.UNSET:
            return strawberry_django.filters.apply(filters, qs, info)
        return qs.active()

    @strawberry_django.field(only=["zulip_id"])
    def zulip_url(self, root: Team, info: Info) -> Optional[str]:
        return root.zulip_url
