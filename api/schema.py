from typing import Iterable, Optional

import strawberry
from strawberry.types.info import Info
from strawberry_django_plus import gql
from strawberry_django_plus.gql import relay
from strawberry_django_plus.optimizer import DjangoOptimizerExtension

from people.models import Person

from . import types


@strawberry.type
class Query:
    person: Optional[types.PersonType] = gql.django.node()
    all_people: relay.Connection[types.PersonType] = gql.django.connection()


schema = strawberry.Schema(query=Query, extensions=[DjangoOptimizerExtension])
