from django.urls import path
from django.views.decorators.csrf import csrf_exempt
from strawberry.django.views import AsyncGraphQLView

from api.schema import schema

urlpatterns = [
    path(
        "graphql/", csrf_exempt(AsyncGraphQLView.as_view(schema=schema)), name="graphql"
    ),
]
