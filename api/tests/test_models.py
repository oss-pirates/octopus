import pytest

from ..models import ApiToken

pytestmark = pytest.mark.django_db


def test_api_token__generates_token():
    api_token = ApiToken(name="test", scopes=[])
    assert len(api_token.token) > 50


def test_api_token__save__validate_scopes__empty(api_token_factory):
    try:
        api_token_factory(scopes=[])
    except ValueError:
        pytest.fail()


def test_api_token__save__validate_scopes__valid(api_token_factory):
    try:
        api_token_factory(scopes=[ApiToken.PERSON_EMAIL])
    except ValueError:
        pytest.fail()


def test_api_token__save__validate_scopes__unknown(api_token_factory):
    with pytest.raises(ValueError):
        api_token_factory(scopes=["potatoes"])
