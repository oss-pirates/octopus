import pytest

from ..utils import ToastUiWidget


def test_clean_toast_ui_content__image():
    body = """asdf![Snímek 45.30.png](data:image/png;base64,iVBJQ0MgUHJvZm)ghjkl"""
    assert ToastUiWidget.clean_content(body) == "asdfghjkl"


def test_clean_toast_ui_content__escaping():
    body = r"- skákal\, pes\, přes 1\.1\.2024"
    assert ToastUiWidget.clean_content(body) == "- skákal, pes, přes 1.1.2024"
