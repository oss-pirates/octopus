import re

from .models import ApiToken


class AuthorizationMiddleware:
    """
    Graphene middleware for extending context with auth_scopes when correct
    token is found in authorization header.
    """

    def resolve(self, next, root, info, **args):
        info.context.auth_scopes = []

        if "Authorization" in info.context.headers:
            auth_header = info.context.headers.get("Authorization", "")
            m = re.match(r"Bearer (?P<token>.+)", auth_header)
            if m:
                token = m.group("token")
                try:
                    api_token = ApiToken.objects.get(token=token)
                    info.context.auth_scopes = api_token.scopes
                except ApiToken.DoesNotExist:
                    pass

        return next(root, info, **args)
