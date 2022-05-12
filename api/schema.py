from typing import Optional

import strawberry
from strawberry_django_plus import gql
from strawberry_django_plus.gql import relay
from strawberry_django_plus.optimizer import DjangoOptimizerExtension

from . import types


@strawberry.type
class Query:
    person: Optional[types.PersonType] = gql.django.node()
    all_people: relay.Connection[types.PersonType] = gql.django.connection()
    group: Optional[types.GroupType] = gql.django.node()
    all_groups: relay.Connection[types.GroupType] = gql.django.connection()


schema = strawberry.Schema(query=Query, extensions=[DjangoOptimizerExtension])
