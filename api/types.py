from typing import Iterable, List, Optional, cast

import strawberry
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
    is_verified: gql.auto
    username: gql.auto
    degree_before_name: gql.auto
    official_first_name: gql.auto
    official_last_name: gql.auto
    degree_after_name: gql.auto
    display_first_name: gql.auto
    display_last_name: gql.auto
    official_name: str = gql.django.field(
        only=[
            "degree_before_name",
            "official_first_name",
            "official_last_name",
            "degree_after_name",
        ],
    )
    display_name: str = gql.django.field(
        only=[
            "official_first_name",
            "official_last_name",
            "display_first_name",
            "display_last_name",
            "is_display_name_approved",
        ],
    )

    @gql.django.field(
        only=["registration_email", "contact_email", "username_clean", "status"]
    )
    def email(self, root: Person, info: Info) -> Optional[str]:
        if ApiToken.PERSON_EMAIL in info.context.request.auth_scopes:
            return root.first_available_email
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
    memberships: Optional[List[GroupMembershipType]]
