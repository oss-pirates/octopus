import graphene
from graphene import relay
from graphene_django.filter import DjangoFilterConnectionField

from . import types


class Query(graphene.ObjectType):
    person = relay.Node.Field(types.PersonNode)
    all_people = DjangoFilterConnectionField(types.PersonNode)


schema = graphene.Schema(query=Query)
