"""Defences checked end to end: private networks, cross-site requests, opt-outs, demo mode."""

from __future__ import annotations

import csv
import socket
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient

from pepite import ai, enrich
from pepite.enrich import crawl
from pepite.insights import fetch
from pepite.pipeline import enrich_csv
from pepite.store import Store
from pepite.web.app import create_app
from pepite.web.jobs import Job, JobRunner
from pepite.workflows import engine
from tests.fakes import FakeJobs, FakeSearch, sample_companies, sample_email, sample_person
from tests.test_api import make_settings


@pytest.fixture
def store(tmp_path: Path):
    s = Store(f"sqlite:///{tmp_path / 'security.db'}")
    yield s
    s.close()


@pytest.fixture
def lead(store: Store):
    """A saved person with an address."""
    person = sample_person(sample_companies()[0])
    email = sample_email(f"claire.martin@{person.company_domain}")
    store.save_person(person)
    store.save_email(person.id, email)
    return SimpleNamespace(person=person, address=email.address)


def client(tmp_path: Path, store: Store, base_url: str = "http://127.0.0.1:8000", **kw):
    settings = make_settings(tmp_path, **kw)
    app = create_app(settings, search=FakeSearch(), store=store, jobs=FakeJobs())
    return TestClient(app, base_url=base_url, follow_redirects=False)


# ---- the crawlers never reach a private network


@pytest.fixture
def dial(monkeypatch: pytest.MonkeyPatch):
    """Fake DNS answers per host; records every address a socket is opened to."""
    for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    monkeypatch.setattr(crawl, "CRAWL_DELAY", 0.0)
    net = SimpleNamespace(answers={}, dialled=[])

    def getaddrinfo(host, port, *args, **kwargs):
        answer = net.answers[host]
        ip = answer.pop(0) if len(answer) > 1 else answer[0]
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (ip, port))]

    def create_connection(address, *args, **kwargs):
        host, port = address
        net.dialled.append(getaddrinfo(host, port)[0][4][0] if host in net.answers else host)
        raise ConnectionRefusedError

    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    return net


@pytest.mark.parametrize("read", [crawl.crawl_site, fetch.snapshot_site])
@pytest.mark.parametrize(
    "address", ["127.0.0.1", "10.0.0.8", "169.254.169.254", "::1", "::ffff:127.0.0.1", "fd00::1"]
)
def test_crawl_refuses_private_addresses(dial, read, address: str) -> None:
    dial.answers["acme.example"] = [address]
    assert not read("acme.example").pages
    assert dial.dialled == []


def test_crawl_connects_to_the_address_it_checked(dial) -> None:
    # the name changes to a private address right after the first answer
    dial.answers["acme.example"] = ["93.184.216.34", "127.0.0.1"]
    crawl.crawl_site("acme.example")
    assert dial.dialled == ["93.184.216.34"]


# ---- other websites cannot drive the app


@pytest.mark.parametrize(
    "path", ["/api/lists", "/api/suppression", "/api/enrich", "/settings/data-packs/download"]
)
def test_cross_site_posts_are_refused(tmp_path: Path, store: Store, path: str) -> None:
    c = client(tmp_path, store)
    r = c.post(path, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    assert c.post(path, headers={"Origin": "http://127.0.0.1:8000"}).status_code != 403
    assert c.post(path).status_code != 403  # scripts send no Origin


def test_api_token_is_not_bound_to_an_origin(tmp_path: Path, store: Store) -> None:
    headers = {"Origin": "https://app.example", "Authorization": "Bearer lc_x"}
    r = client(tmp_path, store).post("/api/lists", json={"name": "A"}, headers=headers)
    assert r.status_code == 201


@pytest.mark.parametrize(
    ("host", "mode", "status"),
    [
        ("127.0.0.1:8000", "local", 200),
        ("localhost:8000", "local", 200),
        ("192.168.1.20:8000", "local", 200),
        ("[::1]:8000", "local", 200),
        ("mybox:8000", "local", 200),
        ("mybox.local", "local", 200),
        ("rebind.evil.example:8000", "local", 403),
        ("demo.example", "demo", 200),
        ("crm.example", "server", 200),
    ],
)
def test_app_without_login_only_answers_to_local_names(
    tmp_path: Path, store: Store, host: str, mode: str, status: int
) -> None:
    c = client(tmp_path, store, mode=mode, password="pw" if mode == "server" else None)
    r = c.get("/healthz", headers={"Host": host})
    assert r.status_code == status


def test_pages_cannot_be_framed_by_other_sites(tmp_path: Path, store: Store) -> None:
    r = client(tmp_path, store).get("/opt-out")
    assert r.headers["x-frame-options"] == "SAMEORIGIN"  # the Assistant panel is our own frame


# ---- opt-outs


@pytest.mark.parametrize(
    "typed", ["https://www.acme.example/contact", "www.acme.example", "@acme.example"]
)
def test_domain_opt_out_accepts_what_people_type(store: Store, typed: str) -> None:
    store.add_suppression(typed)
    assert store.is_suppressed("claire@acme.example")
    assert store.remove_suppression(typed) and not store.is_suppressed("claire@acme.example")


def test_api_never_returns_a_suppressed_address(tmp_path: Path, store: Store, lead) -> None:
    c = client(tmp_path, store)
    list_id = store.create_list("L", "people")
    store.add_to_list(list_id, [lead.person.id])
    paths = ("/api/people", f"/api/people/{lead.person.id}", f"/api/lists/{list_id}/items")
    assert all(lead.address in c.get(p).text for p in paths)
    store.add_suppression(lead.address)
    for p in paths:
        r = c.get(p)
        assert r.status_code == 200 and lead.address not in r.text, p


def test_workflows_do_not_pass_on_a_suppressed_address(tmp_path: Path, store: Store, lead) -> None:
    ctx = engine.make_ctx(client(tmp_path, store).app)
    assert "email" in engine.subject_data(engine.person_subject(ctx, lead.person.id, {}))
    store.add_suppression(lead.address)
    assert "email" not in engine.subject_data(engine.person_subject(ctx, lead.person.id, {}))


def test_nothing_is_fetched_for_an_opted_out_domain(
    tmp_path: Path, store: Store, lead, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setattr(enrich, "find_email", lambda p, domain, **kw: calls.append(domain))
    domain = lead.person.company_domain
    store.add_suppression(domain)
    settings = make_settings(tmp_path)
    runner = JobRunner(store, FakeSearch(), settings)
    job = Job("j", "find_email", "x", {"person_id": lead.person.id})
    assert runner._do_find_email(job) == {"suppressed": True}
    runner.shutdown()

    src, out = tmp_path / "in.csv", tmp_path / "out.csv"
    src.write_text(f"name,domain\nClaire Martin,{domain}\n")
    enrich_csv(src, out, store=store, search=FakeSearch(), settings=settings)
    assert calls == [] and "suppressed" in out.read_text(encoding="utf-8-sig")


# ---- files and demo mode


def test_enriched_csv_cannot_carry_formulas(
    tmp_path: Path, store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(enrich, "find_email", lambda *a, **kw: None)
    src, out = tmp_path / "in.csv", tmp_path / "out.csv"
    src.write_text('name,domain,phone,note\nA B,acme.example,+33 1 02 03 04,"=1+1"\n')
    enrich_csv(src, out, store=store, search=FakeSearch(), settings=make_settings(tmp_path))
    row = next(csv.DictReader(out.open(encoding="utf-8-sig")))
    assert row["note"] == "'=1+1" and row["phone"] == "+33 1 02 03 04"


def test_demo_never_calls_the_model(
    tmp_path: Path, store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    monkeypatch.setenv("PEPITE_LLM_URL", "http://llm.example/v1")
    monkeypatch.setenv("PEPITE_LLM_MODEL", "m")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: calls.append(url))
    body = {"text": "logistics companies in Germany"}
    assert client(tmp_path, store, mode="demo").post("/api/ai/parse", json=body).status_code == 200
    assert calls == []
    assert ai.parse_query(body["text"]) and calls  # outside the demo the model is asked
