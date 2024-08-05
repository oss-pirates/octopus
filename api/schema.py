from typing import List, Optional

import strawberry
import strawberry_django
from strawberry.schema.config import StrawberryConfig
from strawberry.types.info import Info
from strawberry_django.optimizer import DjangoOptimizerExtension
from strawberry_django.relay import ListConnectionWithTotalCount

from organization.models import Team

from . import types

config = StrawberryConfig()
config.relay_max_results = 1000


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
    profile: Optional[types.ProfileType] = strawberry_django.node()
    all_profiles: ListConnectionWithTotalCount[types.ProfileType] = (
        strawberry_django.connection()
    )
    team: Optional[types.TeamType] = strawberry_django.node()

    @strawberry_django.connection(ListConnectionWithTotalCount[types.TeamType])
    def all_teams(
        self, info: Info, filters: types.TeamFilter | None = strawberry.UNSET
    ) -> List[Team]:
        # TeamFilter has default `include_terminated = False`. When filter is
        # not set, we have to mimic this defaut behavior.
        queryset = Team.objects.all()
        if filters is not strawberry.UNSET:
            return strawberry_django.filters.apply(filters, queryset, info)
        return queryset.live()


schema = strawberry.Schema(
    query=Query, config=config, extensions=[DjangoOptimizerExtension]
)
