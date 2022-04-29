import pytest

from ..middleware import get_auth_scopes
from ..models import ApiToken

pytestmark = pytest.mark.django_db


def test_authorization__no_token():
    headers = {}
    assert get_auth_scopes(headers) == []


def test_authorization__invalid_token():
    headers = {"Authorization": "Bearer IDDQD"}
    assert get_auth_scopes(headers) == []


def test_authorization__invalid_header(api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"{api_token.token}"}
    assert get_auth_scopes(headers) == []


def test_authorization__valid_token(api_token_factory):
    api_token = api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    headers = {"Authorization": f"Bearer {api_token.token}"}
    assert get_auth_scopes(headers) == [ApiToken.PERSON_EMAIL]
