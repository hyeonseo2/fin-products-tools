from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class PensionItem(BaseModel):
    """Normalized row for pension disclosure/statistics endpoints."""

    title: str
    value: Any | None = None
    organization: str | None = None
    unit: str | None = None
    date: str | None = None
    raw: dict[str, Any] | None = Field(default=None, exclude=True)


class PensionQueryResult(BaseModel):
    """Wrapper returned by 통합연금포털 related API calls."""

    items: list[PensionItem]
    total: int
    category: str | None = None
    page: int = 1
    size: int = 0
    raw_endpoint: str | None = None
