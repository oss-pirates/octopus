import re

from ..utils import (
    coalition_contract_file_path,
    declaration_file_path,
    extra_file_path,
    municipality_verification_file_path,
)


def test_declaration_file_path(mocker):
    instance = mocker.Mock(id=666)
    filename = "foo.jpg"
    path = declaration_file_path(instance, filename)
    pattern = r"elections/declaration/candidate_666\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.jpg"
    assert re.match(pattern, path)


def test_extra_file_path(mocker):
    instance = mocker.Mock(id=42)
    filename = "foo.pdf"
    path = extra_file_path(instance, filename)
    pattern = r"elections/extra/candidate_42\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.pdf"
    assert re.match(pattern, path)


def test_coalition_contract_file_path(mocker):
    instance = mocker.Mock(id=13)
    filename = "foo.pdf"
    path = coalition_contract_file_path(instance, filename)
    pattern = r"elections/coalition_contract/candidates_list_13\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.pdf"
    assert re.match(pattern, path)


def test_municipality_verification_file_path(mocker):
    instance = mocker.Mock(id=7)
    filename = "foo.pdf"
    path = municipality_verification_file_path(instance, filename)
    pattern = r"elections/municipality_verification/candidates_list_7\/[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\.pdf"
    assert re.match(pattern, path)
