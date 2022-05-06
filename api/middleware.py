import asyncio
import re

from asgiref.sync import sync_to_async
from django.utils.decorators import sync_and_async_middleware

from .models import ApiToken


def get_auth_scopes(headers):
    if "Authorization" in headers:
        auth_header = headers.get("Authorization", "")
        m = re.match(r"Bearer (?P<token>.+)", auth_header)
        if m:
            token = m.group("token")
            try:
                api_token = ApiToken.objects.get(token=token)
                return api_token.scopes
            except ApiToken.DoesNotExist:
                pass
    return []


@sync_and_async_middleware
def token_authorization(get_response):
    """
    Django middleware for extending request with auth_scopes when correct
    token is found in authorization header.
    """

    if asyncio.iscoroutinefunction(get_response):

        async def middleware(request):
            request.auth_scopes = await sync_to_async(
                get_auth_scopes, thread_sensitive=True
            )(request.headers)
            return await get_response(request)

    else:

        def middleware(request):
            request.auth_scopes = get_auth_scopes(request.headers)
            return get_response(request)

    return middleware
