"""Company logos: choice of icon, checks on the file, storage, route and templates."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import event

from pepite import insights
from pepite.config import Settings
from pepite.enrich.crawl import Page
from pepite.insights import dnsinfo, fetch, trends
from pepite.store import Store
from pepite.store.insights import CompanyLogoRow, InsightsRepo
from pepite.web.app import create_app
from tests.fakes import FakeJobs, FakeSearch, sample_companies

BASE = "https://nordwind.example"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
ICO = b"\x00\x00\x01\x00" + b"0" * 40
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'


@pytest.fixture(autouse=True)
def _fast(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(fetch.crawl, "CRAWL_DELAY", 0.0)
    monkeypatch.setattr(dnsinfo, "lookup", lambda domain, **kw: {})
    monkeypatch.setattr(trends, "fetch_trends", lambda *a: None)
    fetch.clear_cache()
    yield
    fetch.clear_cache()


@pytest.fixture
def store(tmp_path: Path):
    s = Store(f"sqlite:///{tmp_path / 'logo.db'}")
    yield s
    s.close()


def site(head: str, robots: str = "") -> None:
    respx.get(f"{BASE}/robots.txt").respond(200, text=robots)
    respx.get(f"{BASE}/").respond(200, html=f"<html><head>{head}</head><body>Hi</body></html>")


def snap() -> fetch.Snapshot:
    return fetch.snapshot_site("nordwind.example", delay=0.0)


def test_icon_urls_order_and_sizes() -> None:
    page = Page(
        f"{BASE}/fr/",
        '<link rel="icon" type="image/svg+xml" href="/a"><link rel="icon" href="b.svg?v=1">'
        '<link rel="shortcut icon" sizes="16x16" href="s.png"><link rel="icon" sizes="96x96" '
        'href="l.png"><link rel="mask-icon" href="/m.png">'
        '<link rel="apple-touch-icon-precomposed" sizes="180x180" href="../apple.png">',
    )
    assert fetch.icon_urls(page) == [f"{BASE}/apple.png", f"{BASE}/fr/l.png", f"{BASE}/favicon.ico"]


def test_image_type_reads_the_signature() -> None:
    assert fetch.image_type(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "image/webp"
    assert fetch.image_type(b"\xff\xd8\xff\xe0") == "image/jpeg"
    assert fetch.image_type(b"GIF89a") == "image/gif"
    assert fetch.image_type(ICO) == "image/x-icon"
    assert fetch.image_type(SVG) is None and fetch.image_type(b"") is None


@respx.mock
def test_relative_icon_and_lying_type() -> None:
    site('<link rel="apple-touch-icon" href="img/t.png"><link rel="icon" href="/i.png">')
    respx.get(f"{BASE}/img/t.png").respond(200, content=SVG, content_type="image/png")
    respx.get(f"{BASE}/i.png").respond(200, content=PNG, content_type="text/html")
    assert snap().logo == ("image/png", PNG)  # the lying SVG is skipped, bytes decide the type


@respx.mock
def test_robots_and_icon_are_not_asked_for_as_html() -> None:
    def strict(request: httpx.Request) -> httpx.Response:
        if request.headers["accept"] != "*/*":
            return httpx.Response(406)
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private/\n")
        return httpx.Response(200, content=ICO)

    site('<link rel="icon" href="/private/i.png">')
    respx.get(f"{BASE}/robots.txt").mock(side_effect=strict)
    private = respx.get(f"{BASE}/private/i.png").respond(200, content=PNG)
    respx.get(f"{BASE}/favicon.ico").mock(side_effect=strict)
    assert snap().logo == ("image/x-icon", ICO) and not private.called


@respx.mock
@pytest.mark.parametrize("extra", [0, 1])
def test_size_limit(extra: int) -> None:
    site("")
    data = PNG.ljust(fetch.MAX_LOGO_BYTES + extra, b"0")
    respx.get(f"{BASE}/favicon.ico").respond(200, content=data)
    assert snap().logo == (None if extra else ("image/png", data))


@respx.mock
def test_other_hosts_and_robots_are_respected() -> None:
    site(
        '<link rel="apple-touch-icon" href="http://169.254.169.254/x.png">'
        '<link rel="icon" href="/moved.png">',
        robots="User-agent: *\nDisallow: /favicon.ico\n",
    )
    respx.get(f"{BASE}/moved.png").respond(302, headers={"location": "http://127.0.0.1/x.png"})
    denied = [
        respx.get(url).respond(200, content=PNG)
        for url in (
            "http://169.254.169.254/x.png",
            "http://127.0.0.1/x.png",
            f"{BASE}/favicon.ico",
        )
    ]
    assert snap().logo is None
    assert not any(r.called for r in denied)


@respx.mock
@pytest.mark.parametrize("href", ["/gone.png", "http://[bad", "https://nordwind.example:x/i.png"])
def test_logo_failure_keeps_the_analysis_and_the_old_logo(store: Store, href: str) -> None:
    site(f'<link rel="icon" href="{href}">')
    respx.get(url__regex=rf"{BASE}/(gone|favicon).*").mock(side_effect=httpx.ReadTimeout("slow"))
    company = next(c for c in sample_companies() if c.domain == "nordwind.example")
    InsightsRepo(store.engine).save_logo(company.id, "image/png", PNG)
    result = insights.refresh(store, company)
    assert result.pages_crawled == 1 and not any("stopped early" in n for n in result.notes)
    assert insights.logo(store, company.id) == ("image/png", PNG)


def test_existing_database_gets_the_table(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'old.db'}"
    old = Store(url)
    CompanyLogoRow.__table__.drop(old.engine)
    old.close()
    new = Store(url)
    assert insights.logo_versions(new) == {}
    new.close()


@respx.mock
def test_refresh_then_page_and_route(tmp_path: Path, store: Store) -> None:
    site("")
    respx.get(f"{BASE}/favicon.ico").respond(200, content=ICO)
    company = next(c for c in sample_companies() if c.domain == "nordwind.example")
    insights.refresh(store, company)
    other = next(c for c in sample_companies() if c.id != company.id)
    InsightsRepo(store.engine).save_logo(other.id, "image/png", PNG)
    settings = Settings(home=tmp_path, data_dir=tmp_path / "packs", database_url="sqlite://")
    client = TestClient(create_app(settings, search=FakeSearch(), store=store, jobs=FakeJobs()))

    version = insights.logo_versions(store)[company.id]
    url = f"/companies/{company.id}/logo?v={version}"
    r = client.get(url)
    assert r.content == ICO and r.headers["content-type"] == "image/x-icon"
    assert r.headers["x-content-type-options"] == "nosniff"
    assert "max-age" in r.headers["cache-control"]
    assert client.get("/companies/co_none/logo").status_code == 404

    queries: list[str] = []
    event.listen(
        store.engine, "before_cursor_execute", lambda *a: queries.append(a[2]), named=False
    )
    lst = store.create_list("Logos", "companies")
    for c in sample_companies():
        store.save_company(c)
    store.add_to_list(lst, [c.id for c in sample_companies()])
    for path in ("/companies?q=nordwind", f"/lists/{lst}", f"/companies/{company.id}"):
        queries.clear()
        html = client.get(path).text
        assert f'<img src="{url}" alt=""' in html, path
        assert sum("company_logos" in q for q in queries) == 1, path
