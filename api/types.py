import django_filters
import graphene
from graphene import relay
from graphene_django import DjangoObjectType

from people.models import Person


class PersonFilter(django_filters.FilterSet):
    status = django_filters.CharFilter(lookup_expr="iexact")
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

    class Meta:
        model = Person
        filterset_class = PersonFilter
        fields = (
            "id",
            "status",
            "is_verified",
            "username",
            "official_name",
            "display_name",
        )
        interfaces = (relay.Node,)

    @classmethod
    def get_queryset(cls, queryset, info):
        # show only public people in API until we add authorization to API
        return queryset.visible_in_directory()
