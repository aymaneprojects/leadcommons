"""Moving between pages swaps the content only (static/js/feedback.js): the hooks it needs."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pepite.config import Settings
from pepite.web.app import create_app

WEB = Path(__file__).parents[1] / "src/pepite/web"


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(Settings(home=tmp_path)))


@pytest.mark.parametrize("path", ["/people", "/lists", "/sequences", "/settings/privacy"])
def test_pages_have_what_the_swap_needs(client, path):
    html = client.get(path).text
    for hook in ('<main id="main"', 'id="sidebar"', '<div id="page-dialogs">', 'class="app'):
        assert html.count(hook) == 1, hook
    scripts = re.findall(r'<script src="/static/([^"?]+)', html)
    assert scripts[-1] == "js/feedback.js"  # it must see what the other handlers cancelled


def test_static_urls_are_kept_by_the_browser_until_the_file_changes(client):
    url = re.search(r"/static/css/app\.css\?v=\d+", client.get("/lists").text).group()
    assert "immutable" in client.get(url).headers["cache-control"]
    assert "cache-control" not in client.get("/static/css/app.css").headers


def test_pages_with_one_time_scripts_are_loaded_normally():
    """tools.js and app.js set these pages up once, at load: a swap would leave them dead."""
    js = (WEB / "static/js/feedback.js").read_text()
    source = re.search(r"function plain\(path\) \{ return /(.+)/\.test", js).group(1)
    plain = re.compile(source.replace(r"\/", "/"))
    for path in (
        "/assistant",
        "/assistant/3",
        "/enrich",
        "/workflows/new",
        "/workflows/7",
        "/login",
    ):
        assert plain.search(path), path
    for path in ("/", "/people", "/lists/3", "/workflows", "/workflows/7/toggle", "/settings"):
        assert not plain.search(path), path
