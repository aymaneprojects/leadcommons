"""Company insights storage: one JSON document and one logo per company. Owner: data agent."""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Engine, LargeBinary, String, select
from sqlalchemy.orm import Mapped, mapped_column, sessionmaker

from pepite.models import utcnow
from pepite.store.codec import utc
from pepite.store.tables import Base


class CompanyInsightsRow(Base):
    __tablename__ = "company_insights"

    company_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    data: Mapped[dict[str, Any]] = mapped_column(JSON)
    refreshed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CompanyLogoRow(Base):
    __tablename__ = "company_logos"

    company_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    mime: Mapped[str] = mapped_column(String(32))
    data: Mapped[bytes] = mapped_column(LargeBinary)
    version: Mapped[str] = mapped_column(String(16))  # content hash, used in the image URL


class InsightsRepo:
    """Read and write stored CompanyInsights (imported lazily to keep the store import-light)."""

    def __init__(self, engine: Engine) -> None:
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)

    def get(self, company_id: str):  # -> CompanyInsights | None
        from pepite.insights.model import CompanyInsights

        with self._sessions() as s:
            row = s.get(CompanyInsightsRow, company_id)
            if row is None:
                return None
            insights = CompanyInsights.from_dict(row.data)
            insights.refreshed_at = utc(row.refreshed_at) or insights.refreshed_at
            return insights

    def save(self, insights) -> None:  # insights: CompanyInsights
        with self._sessions.begin() as s:
            row = s.get(CompanyInsightsRow, insights.company_id)
            if row is None:
                row = CompanyInsightsRow(company_id=insights.company_id)
                s.add(row)
            row.data = insights.to_dict()
            row.refreshed_at = insights.refreshed_at

    def delete(self, company_id: str) -> None:
        with self._sessions.begin() as s:
            for table in (CompanyInsightsRow, CompanyLogoRow):
                row = s.get(table, company_id)
                if row is not None:
                    s.delete(row)

    def save_logo(self, company_id: str, mime: str, data: bytes) -> None:
        version = hashlib.sha256(data).hexdigest()[:16]
        with self._sessions.begin() as s:
            s.merge(CompanyLogoRow(company_id=company_id, mime=mime, data=data, version=version))

    def logo(self, company_id: str) -> tuple[str, bytes] | None:
        with self._sessions() as s:
            row = s.get(CompanyLogoRow, company_id)
            return (row.mime, row.data) if row else None

    def logo_versions(self) -> dict[str, str]:
        with self._sessions() as s:
            rows = s.execute(select(CompanyLogoRow.company_id, CompanyLogoRow.version))
            return {company_id: version for company_id, version in rows}
