"""French prospecting pages: labels defined in Python, reference names, data left alone."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pepite.config import Settings
from pepite.models import Company
from pepite.web import search_filters as sf
from pepite.web.app import create_app

FR = {"accept-language": "fr-FR,fr;q=0.9"}


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    home: Path = tmp_path_factory.mktemp("i18n_search")
    settings = Settings(home=home, data_dir=home / "packs")
    settings.database_url = f"sqlite:///{home / 'db.sqlite'}"
    app = create_app(settings)
    # A company named like a UI word keeps its name in French.
    app.state.store.save_company(
        Company(id="co_home", name="Home", domain="home.example.com", country="DE")
    )
    return TestClient(app)


def test_toolbar_and_filter_labels_defined_in_python_are_french(client: TestClient) -> None:
    html = client.get("/companies?all=1", headers=FR).text
    for text in (
        "Trouver des entreprises",
        "Vue par défaut",
        "Pertinence",
        "Localisation",
        "Effectif",
    ):
        assert text in html
    for text in ("Find companies", "Relevance", "Lookalikes", "Website visitors"):
        assert text not in html


def test_country_and_isic_names_are_french_and_still_matched_in_both_languages() -> None:
    from pepite.web import i18n

    assert i18n.tr(sf.COUNTRIES["DE"], "fr") == "Allemagne"
    assert i18n.tr(sf.ISIC_SECTIONS["F"], "fr") == "Construction"
    assert sf.resolve_country("Germany") == sf.resolve_country("Allemagne") == "DE"


def test_a_record_named_like_a_ui_word_is_not_translated(client: TestClient) -> None:
    html = client.get("/companies?tab=saved", headers=FR).text
    assert ">Home<" in html
    assert "Allemagne" in html  # its country, from our own table


def test_label_in_an_expression_attribute_is_french(client: TestClient) -> None:
    html = client.get("/companies?tab=saved", headers=FR).text
    assert 'aria-label="Sélectionner Home"' in html
    assert 'aria-label="Select Home"' in client.get("/companies?tab=saved").text


def test_english_page_is_unchanged_by_the_marks(client: TestClient) -> None:
    html = client.get("/companies?all=1").text
    assert "Find companies" in html and "Relevance" in html and "Germany" in html
