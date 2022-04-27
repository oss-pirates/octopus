import pytest

from ..middleware import AuthorizationMiddleware
from ..models import ApiToken

pytestmark = pytest.mark.django_db


@pytest.fixture
def resolve_auth_middleware(mocker):
    def return_context(root, info, **args):
        return info.context

    def fun(headers=None):
        middleware = AuthorizationMiddleware()
        root = mocker.Mock()
        info = mocker.MagicMock()
        info.context.headers = headers or {}
        return middleware.resolve(return_context, root, info)

    return fun


def test_authorization__no_token(mocker, resolve_auth_middleware):
    headers = {}
    context = resolve_auth_middleware(headers)
    assert context.auth_scopes == []


def test_authorization__invalid_token(mocker, resolve_auth_middleware):
    headers = {"Authorization": "Bearer IDDQD"}
    context = resolve_auth_middleware(headers)
    assert context.auth_scopes == []


def test_authorization__invalid_header(
    mocker, resolve_auth_middleware, api_token_factory
):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"{api_token.token}"}
    context = resolve_auth_middleware(headers)
    assert context.auth_scopes == []


def test_authorization__valid_token(mocker, resolve_auth_middleware, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"Bearer {api_token.token}"}
    context = resolve_auth_middleware(headers)
    assert context.auth_scopes == [ApiToken.PERSON_EMAIL]
