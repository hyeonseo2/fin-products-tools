from __future__ import annotations

from typing import Any

try:
    from mcp import FastMCP  # older mcp versions
except ImportError:  # pragma: no cover - runtime compatibility path
    from mcp.server.fastmcp import FastMCP  # mcp>=1.26

from fss_tools.config import get_settings
from fss_tools.models import ProductKind
from fss_tools.services import FSSDataService
from fss_tools.clients import FSSApiClient

mcp = FastMCP("fin-products-tools")


def _service() -> FSSDataService:
    settings = get_settings()
    return FSSDataService(FSSApiClient(settings))


@mcp.tool()
async def search_financial_company(
    query: str,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
) -> dict[str, Any]:
    """금융회사 검색.

    용도:
    - 금융회사 코드(fin_co_no) 확인용
    - 이후 products 계열 툴에서 company_code로 정밀 조회할 때 사용

    Args:
    - query: 회사명/키워드 (예: "농협", "하나")
    - page, size: 페이지네이션
    - top_group: 권역코드(topFinGrpNo), 기본값 020000(은행)

    Returns:
    - companies, total, page, size, kind, raw_endpoint
    """
    return _service().search_financial_companies(
        query=query,
        page=page,
        size=size,
        top_fin_group_no=top_group,
    ).model_dump()


@mcp.tool()
async def search_savings(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
    all_groups: bool = False,
) -> dict[str, Any]:
    """적금 상품 조회 (finlife savingProductsSearch).

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 단일 조회 시 권역코드(topFinGrpNo), 기본값 020000(은행)
    - all_groups: True면 은행(020000)+저축은행(030300) 통합 조회

    Returns:
    - products, total, page, size, kind, raw_endpoint
    - all_groups=True인 경우 groups=["020000","030300"] 포함
    """
    svc = _service()
    if not all_groups:
        return svc.search_products(
            kind=ProductKind.SAVING,
            query=query,
            page=page,
            size=size,
            top_fin_group_no=top_group,
            finance_cd=company_code,
        ).model_dump()

    r1 = svc.search_products(ProductKind.SAVING, query=query, page=page, size=size, top_fin_group_no="020000", finance_cd=company_code)
    r2 = svc.search_products(ProductKind.SAVING, query=query, page=page, size=size, top_fin_group_no="030300", finance_cd=company_code)

    merged = []
    seen: set[tuple[str | None, str, str | None]] = set()
    for p in [*r1.products, *r2.products]:
        key = (p.source_key, p.product_name, p.bank_name)
        if key in seen:
            continue
        seen.add(key)
        merged.append(p)

    return {
        "products": [p.model_dump() for p in merged],
        "total": len(merged),
        "page": page,
        "size": size,
        "kind": ProductKind.SAVING.value,
        "raw_endpoint": "finlife_saving_search_all",
        "groups": ["020000", "030300"],
    }


@mcp.tool()
async def search_deposits(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
    all_groups: bool = False,
) -> dict[str, Any]:
    """정기예금 상품 조회 (finlife depositProductsSearch).

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 단일 조회 시 권역코드(topFinGrpNo), 기본값 020000(은행)
    - all_groups: True면 은행(020000)+저축은행(030300) 통합 조회

    Returns:
    - products, total, page, size, kind, raw_endpoint
    - all_groups=True인 경우 groups=["020000","030300"] 포함
    """
    svc = _service()
    if not all_groups:
        return svc.search_products(
            kind=ProductKind.DEPOSIT,
            query=query,
            page=page,
            size=size,
            top_fin_group_no=top_group,
            finance_cd=company_code,
        ).model_dump()

    r1 = svc.search_products(ProductKind.DEPOSIT, query=query, page=page, size=size, top_fin_group_no="020000", finance_cd=company_code)
    r2 = svc.search_products(ProductKind.DEPOSIT, query=query, page=page, size=size, top_fin_group_no="030300", finance_cd=company_code)

    merged = []
    seen: set[tuple[str | None, str, str | None]] = set()
    for p in [*r1.products, *r2.products]:
        key = (p.source_key, p.product_name, p.bank_name)
        if key in seen:
            continue
        seen.add(key)
        merged.append(p)

    return {
        "products": [p.model_dump() for p in merged],
        "total": len(merged),
        "page": page,
        "size": size,
        "kind": ProductKind.DEPOSIT.value,
        "raw_endpoint": "finlife_deposit_search_all",
        "groups": ["020000", "030300"],
    }


@mcp.tool()
async def search_pension_saving(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
    all_groups: bool = False,
) -> dict[str, Any]:
    """연금저축 상품 조회.

    기본 동작:
    - all_groups=False: top_group 단일 권역 조회

    통합 동작:
    - all_groups=True: 보험(050000) + 금융투자(060000) 2회 조회 후 병합/중복제거

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 단일 조회 시 권역코드(topFinGrpNo)
    - all_groups: True면 050000+060000 통합 조회

    Returns:
    - products, total, page, size, kind, raw_endpoint
    - all_groups=True인 경우 groups=["050000","060000"] 포함
    """
    svc = _service()
    if not all_groups:
        return svc.search_products(
            kind=ProductKind.PENSION_SAVING,
            query=query,
            page=page,
            size=size,
            top_fin_group_no=top_group,
            finance_cd=company_code,
        ).model_dump()

    r1 = svc.search_products(
        kind=ProductKind.PENSION_SAVING,
        query=query,
        page=page,
        size=size,
        top_fin_group_no="050000",
        finance_cd=company_code,
    )
    r2 = svc.search_products(
        kind=ProductKind.PENSION_SAVING,
        query=query,
        page=page,
        size=size,
        top_fin_group_no="060000",
        finance_cd=company_code,
    )

    merged = []
    seen: set[tuple[str | None, str, str | None]] = set()
    for p in [*r1.products, *r2.products]:
        key = (p.source_key, p.product_name, p.bank_name)
        if key in seen:
            continue
        seen.add(key)
        merged.append(p)

    return {
        "products": [p.model_dump() for p in merged],
        "total": len(merged),
        "page": page,
        "size": size,
        "kind": ProductKind.PENSION_SAVING.value,
        "raw_endpoint": "finlife_pension_saving_search_all",
        "groups": ["050000", "060000"],
    }


@mcp.tool()
async def search_mortgage(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
) -> dict[str, Any]:
    """주택담보대출 상품 조회 (finlife mortgageLoanProductsSearch).

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 권역코드(topFinGrpNo), 기본값 020000(은행)

    Returns:
    - products, total, page, size, kind, raw_endpoint
    """
    return _service().search_products(
        kind=ProductKind.MORTGAGE,
        query=query,
        page=page,
        size=size,
        top_fin_group_no=top_group,
        finance_cd=company_code,
    ).model_dump()


@mcp.tool()
async def search_jeonse(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
) -> dict[str, Any]:
    """전세자금대출 상품 조회 (finlife rentHouseLoanProductsSearch).

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 권역코드(topFinGrpNo), 기본값 020000(은행)

    Returns:
    - products, total, page, size, kind, raw_endpoint
    """
    return _service().search_products(
        kind=ProductKind.JEONSE,
        query=query,
        page=page,
        size=size,
        top_fin_group_no=top_group,
        finance_cd=company_code,
    ).model_dump()


@mcp.tool()
async def search_personal_loan(
    query: str | None = None,
    company_code: str | None = None,
    page: int = 1,
    size: int = 20,
    top_group: str = "020000",
) -> dict[str, Any]:
    """개인신용대출 상품 조회 (finlife creditLoanProductsSearch).

    Args:
    - query: 회사명/코드 검색어. 내부적으로 financeCd로 매핑됨
    - company_code: 금융회사 코드(fin_co_no). 지정 시 query보다 우선
    - page, size: 페이지네이션
    - top_group: 권역코드(topFinGrpNo), 기본값 020000(은행)

    Returns:
    - products, total, page, size, kind, raw_endpoint
    """
    return _service().search_products(
        kind=ProductKind.PERSONAL_LOAN,
        query=query,
        page=page,
        size=size,
        top_fin_group_no=top_group,
        finance_cd=company_code,
    ).model_dump()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
