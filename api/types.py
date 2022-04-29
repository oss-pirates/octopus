import django_filters
import graphene
from graphene import relay
from graphene_django import DjangoObjectType
from graphene_django.filter import DjangoFilterConnectionField

from organization.config import VOTERS_GROUPS_KEYS
from organization.models import Group, GroupMembership
from people.models import Person

from .models import ApiToken


class PersonFilter(django_filters.FilterSet):
    status = django_filters.ChoiceFilter(choices=Person.STATUS_CHOICES)
    username = django_filters.CharFilter(lookup_expr="iexact")
    search = django_filters.CharFilter(method="person_search")

    class Meta:
        model = Person
        fields = ("status", "username", "search")

    def person_search(self, queryset, name, value):
        return queryset.search(value)


class PersonNode(DjangoObjectType):
    official_name = graphene.String()
    display_name = graphene.String()
    email = graphene.String()

    class Meta:
        model = Person
        filterset_class = PersonFilter
        fields = (
            "id",
            "status",
            "is_verified",
            "username",
            "official_name",
            "degree_before_name",
            "official_first_name",
            "official_last_name",
            "degree_after_name",
            "display_name",
            "display_first_name",
            "display_last_name",
        )
        interfaces = (relay.Node,)

    @classmethod
    def get_queryset(cls, queryset, info):
        # show only public people in API until we add authorization to API
        return queryset.visible_in_directory()

    def resolve_email(root, info):
        if ApiToken.PERSON_EMAIL in info.context.auth_scopes:
            return root.first_available_email
        return None


class GroupMembershipNode(DjangoObjectType):
    class Meta:
        model = GroupMembership
        fields = ("id", "group", "person", "is_auto")
        filter_fields = ("group", "person", "is_auto")
        interfaces = (relay.Node,)

    @classmethod
    def get_queryset(cls, queryset, info):
        return queryset.select_related("person")


class GroupFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(lookup_expr="icontains")
    management = django_filters.ChoiceFilter(choices=Group.MANAGEMENT_CHOICES)
    only_voters = django_filters.BooleanFilter(method="filter_voters")

    class Meta:
        model = Group
        fields = ("name", "management")

    def filter_voters(self, queryset, name, value):
        if value is True:
            return queryset.filter(config_key__in=VOTERS_GROUPS_KEYS)
        return queryset


class GroupNode(DjangoObjectType):
    memberships = DjangoFilterConnectionField(GroupMembershipNode)

    class Meta:
        model = Group
        filterset_class = GroupFilter
        fields = ("id", "name", "management")
        interfaces = (relay.Node,)

    def resolve_memberships(root, info, **kwargs):
        return root.groupmembership_set.all()
