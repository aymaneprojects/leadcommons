"""FastAPI dependencies and the shared Jinja2 environment. SHARED CONTRACT."""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import Any

from fastapi import Request, Response
from fastapi.staticfiles import StaticFiles

from pepite import insights
from pepite.web.i18n import LocaleTemplates, install_filters

WEB_DIR = Path(__file__).parent
TEMPLATES_DIR = WEB_DIR / "templates"
STATIC_DIR = WEB_DIR / "static"


def _logo_context(request: Request) -> dict[str, Any]:
    """co_logo(company_id) for templates: a URL, or None for the monogram.

    shortcut: reads every logo id once per page, query by the page's ids past ~100k logos."""

    @cache
    def versions() -> dict[str, str]:
        try:
            return insights.logo_versions(request.app.state.store)
        except Exception:  # never break a page for missing logos
            return {}

    def co_logo(company_id: str | None) -> str | None:
        version = versions().get(company_id)
        return f"/companies/{company_id}/logo?v={version}" if version else None

    return {"co_logo": co_logo}


# English, or the request's language (pepite.web.i18n).
templates = LocaleTemplates(directory=str(TEMPLATES_DIR), context_processors=[_logo_context])
install_filters(templates.env)


def asset(path: str) -> str:
    """URL of a static file; it changes with the file, so browsers may keep it for good."""
    return f"/static/{path}?v={int((STATIC_DIR / path).stat().st_mtime)}"


templates.env.globals["asset"] = asset


class CachedStatic(StaticFiles):
    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(*args, **kwargs)
        if b"v=" in args[2].get("query_string", b""):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def get_settings(request: Request) -> Any:
    return request.app.state.settings


def get_search(request: Request) -> Any:  # pepite.search.CompanySearch
    return request.app.state.search


def get_store(request: Request) -> Any:  # pepite.store.Store
    return request.app.state.store


def get_jobs(request: Request) -> Any:  # pepite.web.jobs.JobRunner
    return request.app.state.jobs
