"""Narrow screens: the sidebar is a drawer, and nothing floats over the content."""

import re

import pytest
from fastapi.testclient import TestClient

from pepite.web.deps import STATIC_DIR
from tests.test_shell_parity_v3 import app, client  # noqa: F401 (fixtures)

SHELL = (STATIC_DIR / "css" / "shell.css").read_text()
NARROW = SHELL.split("/* ---------- narrow screens")[1]


@pytest.mark.parametrize("path", ["/", "/companies", "/settings"])
def test_menu_button_targets_the_sidebar(client: TestClient, path: str) -> None:  # noqa: F811
    html = client.get(path).text
    button = re.search(r"<a [^>]*data-nav-open[^>]*>", html)
    assert button, "menu button missing"
    # href + :target opens the drawer without JavaScript
    assert 'href="#sidebar"' in button.group(0) and 'aria-expanded="false"' in button.group(0)
    assert 'aria-controls="sidebar"' in button.group(0) and "aria-label=" in button.group(0)
    assert len(re.findall(r'id="sidebar"', html)) == 1
    assert html.index('id="sidebar"') < html.index("data-nav-close") < html.index('id="main"')


def test_closed_drawer_is_hidden_and_help_does_not_float() -> None:
    sidebar = re.search(r"\n  \.sidebar \{([^}]*)\}", NARROW)
    assert sidebar and "position: fixed" in sidebar.group(1)
    assert "visibility: hidden" in sidebar.group(1), "a closed drawer must not take focus"
    assert "html.nav-open .sidebar, .sidebar:target { visibility: visible" in NARROW
    assert re.search(r"\.help-fab \{ position: relative", NARROW)


def test_sidebar_footer_cannot_outgrow_the_sidebar() -> None:
    foot = re.search(r"\.side-foot \{([^}]*)\}", SHELL)
    assert foot and "minmax(0, 1fr)" in foot.group(1)
    links = re.search(r"^\.nav-link \{([^}]*)\}", SHELL, re.M)
    assert links and "white-space: normal" in links.group(1)


def test_filters_start_closed_on_narrow_screens_and_dropdowns_stay_on_screen() -> None:
    js = (STATIC_DIR / "js" / "app.js").read_text()
    assert 'saved === "1" || (narrow.matches && saved !== "0")' in js
    assert 'addEventListener("toggle"' in js


def test_scroll_boxes_contain_their_absolute_children() -> None:
    # a .sr-only label inside a scrolled table otherwise widens the whole page
    app_css = (STATIC_DIR / "css" / "app.css").read_text()
    assert ".table-wrap { position: relative;" in app_css
