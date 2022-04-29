import graphene
from graphene import relay
from graphene_django.debug import DjangoDebug
from graphene_django.filter import DjangoFilterConnectionField

from organization.models import Group

from . import types


class Query(graphene.ObjectType):
    person = relay.Node.Field(types.PersonNode)
    all_people = DjangoFilterConnectionField(types.PersonNode)
    group = relay.Node.Field(types.GroupNode)
    all_groups = DjangoFilterConnectionField(types.GroupNode)

    debug = graphene.Field(DjangoDebug, name="_debug")


schema = graphene.Schema(query=Query)
