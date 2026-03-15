from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class GuideCategory(str, Enum):
    FCN_INFO = "fcnInfo"
    FNNC_MNG_INFO = "fnncMngInfo"
    FVSTT_GNRL = "fvsttGnrl"
    TIP = "tip"
    BODO_INFO = "bodoInfo"
    RECRUIT_INFO = "recruitInfo"
    FEALM_MNG = "fealmMng"


class FinancialGuide(BaseModel):
    """Normalized guide/info item from FSS documentation-like endpoints."""

    guide_id: str
    title: str
    summary: str | None = None
    category: str | None = None
    source_url: str | None = None
    published_at: str | None = None
    raw: dict[str, Any] | None = Field(default=None, exclude=True)


class GuideResult(BaseModel):
    guides: list[FinancialGuide]
    total: int
    page: int = 1
    size: int = 0
    kind: str | None = None
    raw_endpoint: str | None = None
