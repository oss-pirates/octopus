import re

from .models import ApiToken


def token_authorization(get_response):
    """
    Django middleware for extending request with auth_scopes when correct
    token is found in authorization header.
    """

    def middleware(request):
        request.auth_scopes = []

        if "Authorization" in request.headers:
            auth_header = request.headers.get("Authorization", "")
            m = re.match(r"Bearer (?P<token>.+)", auth_header)
            if m:
                token = m.group("token")
                try:
                    api_token = ApiToken.objects.get(token=token)
                    request.auth_scopes = api_token.scopes
                except ApiToken.DoesNotExist:
                    pass

        return get_response(request)

    return middleware
