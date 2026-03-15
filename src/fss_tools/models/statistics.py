from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class StatisticsCategory(str, Enum):
    FNNC_MRKT = "fnncMrkt"
    BANK_MNGMT = "bankMngmt"
    INVT_TREND = "invtTrend"
    FINANCIAL_STATISTICS = "financial_statistics"


class FinancialStatistic(BaseModel):
    """General normalized statistic entry."""

    date: str | None = None
    metric: str
    value: str | float | int
    unit: str | None = None
    category: str | None = None
    region: str | None = None
    raw: dict[str, Any] | None = Field(default=None, exclude=True)


class StatisticsResult(BaseModel):
    """Wrapper returned by statistics endpoint."""

    statistics: list[FinancialStatistic]
    as_of: str | None = None
    category: str | None = None
    raw_endpoint: str | None = None
