import pytest

from ..utils import ToastUiWidget


def test_clean_toast_ui_content():
    body = """asdf![Snímek 45.30.png](data:image/png;base64,iVBJQ0MgUHJvZm)ghjkl"""
    assert ToastUiWidget.clean_content(body) == "asdfghjkl"
