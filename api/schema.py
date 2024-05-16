from typing import Optional

import strawberry
import strawberry_django
from strawberry_django.optimizer import DjangoOptimizerExtension
from strawberry_django.relay import ListConnectionWithTotalCount

from . import types


@strawberry.type
class Query:
    person: Optional[types.PersonType] = strawberry_django.node()
    all_people: ListConnectionWithTotalCount[types.PersonType] = (
        strawberry_django.connection()
    )
    group: Optional[types.GroupType] = strawberry_django.node()
    all_groups: ListConnectionWithTotalCount[types.GroupType] = (
        strawberry_django.connection()
    )


schema = strawberry.Schema(query=Query, extensions=[DjangoOptimizerExtension])
