from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class FinancialCompany(BaseModel):
    """Normalized financial company/search result item."""

    company_code: str | None = None
    company_name: str
    branch_location: str | None = None
    city: str | None = None
    raw: dict[str, Any] | None = Field(default=None, exclude=True)


class FinancialCompanySearchResult(BaseModel):
    """Wrapper returned by financial company search."""

    companies: list[FinancialCompany]
    total: int
    page: int
    size: int
    kind: str | None = None
    raw_endpoint: str | None = None
