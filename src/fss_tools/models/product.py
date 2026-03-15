from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ProductType(str, Enum):
    SAVINGS = "saving"
    DEPOSIT = "deposit"


class ProductKind(str, Enum):
    """상품한눈에 검색 메뉴에서 실제로 지원하는 대상만 노출한다."""

    OVERVIEW = "overview"
    SAVING = "saving"
    DEPOSIT = "deposit"
    PENSION_SAVING = "pension_saving"
    MORTGAGE = "mortgage"
    JEONSE = "jeonse"
    PERSONAL_LOAN = "personal_loan"


class Product(BaseModel):
    """Normalized common fields across products."""

    product_type: ProductType
    product_name: str
    bank_name: str | None = None
    rate: float | None = None
    term_months: int | None = None
    currency: str | None = None
    source_key: str | None = None
    raw: dict[str, Any] | None = Field(default=None, exclude=True)


class SavingsProduct(Product):
    """Savings product normalized model."""

    product_type: ProductType = ProductType.SAVINGS
    monthly_limit: int | None = None


class DepositProduct(Product):
    """Deposit product normalized model."""

    product_type: ProductType = ProductType.DEPOSIT
    min_deposit: int | None = None


class ProductSearchResult(BaseModel):
    """Wrapper returned by search endpoints."""

    products: list[Product]
    total: int
    page: int
    size: int
    kind: str | None = None
    raw_endpoint: str | None = None
