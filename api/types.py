from typing import Iterable, List, Optional, cast

import strawberry
from django.conf import settings
from django.db.models import QuerySet
from strawberry.types.info import Info
from strawberry_django_plus import gql
from strawberry_django_plus.gql import relay

from organization.models import Group, GroupMembership
from people.models import Person

from .models import ApiToken

PersonStatus = strawberry.enum(Person.Status)
GroupManagement = strawberry.enum(Group.Management)


@gql.django.filter(Person, lookups=True)
class PersonFilter:
    username: gql.auto
    keycloak_id: gql.auto
    status: Optional[PersonStatus]
    status_in: Optional[List[PersonStatus]]
    search: Optional[str]

    def filter_search(self, queryset: QuerySet[Person]) -> QuerySet[Person]:
        return queryset.search(self.search)

    def filter_status_in(self, queryset: QuerySet[Person]) -> QuerySet[Person]:
        return queryset.filter(status__in=self.status_in)


@gql.django.type(Person, filters=PersonFilter)
class PersonType(relay.Node):
    status: gql.auto
    username: gql.auto
    keycloak_id: gql.auto
    group_memberships: Optional[List["GroupMembershipType"]]

    @gql.django.field(only=["status", "is_verified"])
    def is_verified(self, root: Person, info: Info) -> Optional[bool]:
        return root.is_verified if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "official_first_name"])
    def official_first_name(self, root: Person, info: Info) -> Optional[str]:
        return root.official_first_name if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "official_last_name"])
    def official_last_name(self, root: Person, info: Info) -> Optional[str]:
        return root.official_last_name if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "degree_before_name"])
    def degree_before_name(self, root: Person, info: Info) -> Optional[str]:
        return root.degree_before_name if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "degree_after_name"])
    def degree_after_name(self, root: Person, info: Info) -> Optional[str]:
        return root.degree_after_name if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "display_first_name"])
    def display_first_name(self, root: Person, info: Info) -> Optional[str]:
        return root.display_first_name if root.is_visible_in_directory else None

    @gql.django.field(only=["status", "display_last_name"])
    def display_last_name(self, root: Person, info: Info) -> Optional[str]:
        return root.display_last_name if root.is_visible_in_directory else None

    @gql.django.field(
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

    @gql.django.field(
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

    @gql.django.field(
        only=["registration_email", "contact_email", "username_clean", "status"]
    )
    def email(self, root: Person, info: Info) -> Optional[str]:
        if ApiToken.PERSON_EMAIL in info.context.request.auth_scopes:
            return root.first_available_email
        return None

    @gql.django.field(only=["status"])
    def profile_photo(self, root: Person, info: Info) -> Optional[str]:
        if root.is_visible_in_directory and root.profile_photo:
            return f"{settings.DIRECTORY_URL}/media/{root.profile_photo}"
        return None

    @classmethod
    def get_queryset(cls, queryset: QuerySet[Person], info: Info) -> QuerySet[Person]:
        return queryset.visible_in_directory()


@gql.django.type(GroupMembership)
class GroupMembershipType(relay.Node):
    person: PersonType
    group: "GroupType"
    is_auto: gql.auto


@gql.django.filter(Group, lookups=True)
class GroupFilter:
    name: gql.auto
    shortcut: gql.auto
    management: Optional[GroupManagement]
    voting: gql.auto


@gql.django.type(Group, filters=GroupFilter)
class GroupType(relay.Node):
    name: gql.auto
    shortcut: gql.auto
    management: gql.auto
    voting: gql.auto
    forum_id: gql.auto
    memberships: Optional[List[GroupMembershipType]]

    @gql.django.field(only=["rejman_code"])
    def rejman_code(self, root: Group, info: Info) -> Optional[str]:
        if ApiToken.GROUP_REJMAN_CODE in info.context.request.auth_scopes:
            return root.rejman_code
        return None
