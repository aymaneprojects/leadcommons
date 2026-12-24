"""The public page: open to everyone, the front door of the demo, absent from a normal app's "/"."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pepite.web.deps import STATIC_DIR
from tests.test_engage_pages import make_app

CHECKLIST = 'class="app'  # the application shell, which the public page does not have


def client_for(tmp_path: Path, **kw: object) -> TestClient:
    return TestClient(make_app(tmp_path, **kw), follow_redirects=False)


def test_welcome_is_public_even_when_a_password_protects_the_app(tmp_path: Path) -> None:
    c = client_for(tmp_path, password="pw")
    assert c.get("/welcome").status_code == 200
    assert c.get("/").headers["location"].startswith("/login")
    assert 'href="/welcome"' in c.get("/login").text


def test_demo_opens_on_the_public_page_and_keeps_the_checklist(tmp_path: Path) -> None:
    c = client_for(tmp_path, mode="demo")
    front = c.get("/")
    assert front.status_code == 200 and 'href="/companies">Try the demo' in front.text
    assert CHECKLIST not in front.text
    hub = c.get("/onboarding").text
    assert CHECKLIST in hub and re.search(r'class="nav-link" href="/onboarding"', hub)


def test_a_normal_app_still_opens_on_its_own_home(tmp_path: Path) -> None:
    c = client_for(tmp_path)
    home = c.get("/").text
    assert CHECKLIST in home and re.search(r'class="nav-link" href="/"', home)
    assert 'href="/">Open Pépite' in c.get("/welcome").text


@pytest.mark.parametrize("lang", ["en", "fr"])
def test_pictures_are_local_light_and_sized(tmp_path: Path, lang: str) -> None:
    page = client_for(tmp_path, mode="demo").get("/", headers={"accept-language": lang}).text
    images = re.findall(r"<img [^>]+>", page)
    total = 0
    for img in images:
        assert re.search(r'width="\d+" height="\d+"', img) and "alt=" in img
        path = re.search(r'src="/static/([^"]+)"', img)
        assert path, "photos are served by the app, never by a third party"
        total += (STATIC_DIR / path.group(1)).stat().st_size
    assert images and total < 700_000


def test_the_public_page_is_fully_french(tmp_path: Path) -> None:
    page = client_for(tmp_path, mode="demo").get("/", headers={"accept-language": "fr"}).text
    assert '<html lang="fr"' in page and "La prospection qui ne coûte rien" in page
    assert 'content="Prospection B2B gratuite' in page
    for english in (" the ", " your ", " and "):
        assert english not in re.sub(r"<[^>]+>", " ", page)
