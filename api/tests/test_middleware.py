import pytest

from ..middleware import token_authorization
from ..models import ApiToken

pytestmark = pytest.mark.django_db


@pytest.fixture
def resolve_token_authorization(mocker):
    def fun(headers=None):
        middleware = token_authorization(lambda request: request)
        request = mocker.MagicMock()
        request.headers = headers or {}
        return middleware(request)

    return fun


def test_authorization__no_token(resolve_token_authorization):
    headers = {}
    request = resolve_token_authorization(headers)
    assert request.auth_scopes == []


def test_authorization__invalid_token(resolve_token_authorization):
    headers = {"Authorization": "Bearer IDDQD"}
    request = resolve_token_authorization(headers)
    assert request.auth_scopes == []


def test_authorization__invalid_header(resolve_token_authorization, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"{api_token.token}"}
    request = resolve_token_authorization(headers)
    assert request.auth_scopes == []


def test_authorization__valid_token(resolve_token_authorization, api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"Bearer {api_token.token}"}
    request = resolve_token_authorization(headers)
    assert request.auth_scopes == [ApiToken.PERSON_EMAIL]
