from typing import List, Optional

import strawberry
from django.db.models import QuerySet
from strawberry.types.info import Info
from strawberry_django_plus import gql
from strawberry_django_plus.gql import relay

from organization.config import VOTERS_GROUPS_KEYS
from organization.models import Group, GroupMembership
from people.models import Person

from .models import ApiToken

PersonStatus = strawberry.enum(Person.Status)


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


# class GroupMembershipNode(DjangoObjectType):
#     class Meta:
#         model = GroupMembership
#         fields = ("id", "group", "person", "is_auto")
#         filter_fields = ("group", "person", "is_auto")
#         interfaces = (relay.Node,)

#     @classmethod
#     def get_queryset(cls, queryset, info):
#         return queryset.select_related("person")


# class GroupFilter(django_filters.FilterSet):
#     name = django_filters.CharFilter(lookup_expr="icontains")
#     management = django_filters.ChoiceFilter(choices=Group.MANAGEMENT_CHOICES)
#     only_voters = django_filters.BooleanFilter(method="filter_voters")

#     class Meta:
#         model = Group
#         fields = ("name", "management")

#     def filter_voters(self, queryset, name, value):
#         if value is True:
#             return queryset.filter(config_key__in=VOTERS_GROUPS_KEYS)
#         return queryset


# class GroupNode(DjangoObjectType):
#     memberships = DjangoFilterConnectionField(GroupMembershipNode)

#     class Meta:
#         model = Group
#         filterset_class = GroupFilter
#         fields = ("id", "name", "management")
#         interfaces = (relay.Node,)

#     def resolve_memberships(root, info, **kwargs):
#         return root.groupmembership_set.all()
