from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from fss_tools.clients import FSSApiClient
from fss_tools.models import ProductType, ProductKind, ProductSearchResult, SavingsProduct, DepositProduct
from fss_tools.models import FinancialStatistic, StatisticsResult, StatisticsCategory
from fss_tools.models import FinancialGuide, GuideResult, GuideCategory
from fss_tools.models import PensionItem, PensionQueryResult
from fss_tools.models import FinancialCompany, FinancialCompanySearchResult


class PensionKind(str, Enum):
    """키로 사용하는 통합연금포털 메뉴 식별자."""

    PS_CORP_LIST = "psCorpList"
    PS_PROD_LIST = "psProdList"
    PS_GUARANTEED_PROD_LIST = "psGuaranteedProdList"
    RP_CORP_RESULT_LIST = "rpCorpResultList"
    RP_CORP_BURDEN_RATIO_LIST = "rpCorpBurdenRatioList"
    RP_CORP_CUSTOM_FEE_LIST = "rpCorpCustomFeeList"
    RP_GUARANTEED_PROD_SUPPLY_LIST = "rpGuaranteedProdSupplyList"
    RP_GUARANTEED_PROD_LIST = "rpGuaranteedProdList"
    PENSION_STAT = "pensionStat"
    PUBLIC_PENSION_STAT = "publicPensionStat"
    PERSONAL_PENSION_STAT = "personalPensionStat"
    RETIREMENT_PENSION_STAT = "retirementPensionStat"


class FinancialStatisticsKind(str, Enum):
    """FISIS 기반 금융통계정보 조회 API 분기."""

    STATISTICS_INFO_SEARCH = "statisticsInfoSearch"
    STATISTICS_LIST_SEARCH = "statisticsListSearch"
    ACCOUNT_LIST_SEARCH = "accountListSearch"
    COMPANY_SEARCH = "companySearch"


class FSSDataService:
    """Core service that converts API responses into normalized Pydantic models."""

    PRODUCT_KIND_TO_TYPE: dict[ProductKind, ProductType] = {
        ProductKind.SAVING: ProductType.SAVINGS,
        ProductKind.PENSION_SAVING: ProductType.SAVINGS,
        ProductKind.DEPOSIT: ProductType.DEPOSIT,
        ProductKind.MORTGAGE: ProductType.DEPOSIT,
        ProductKind.JEONSE: ProductType.DEPOSIT,
        ProductKind.PERSONAL_LOAN: ProductType.DEPOSIT,
    }

    def __init__(self, client: FSSApiClient) -> None:
        self.client = client

    # ---------- shared helpers ----------
    @staticmethod
    def _unwrap(payload: dict[str, Any]) -> Any:
        """Unwrap nested response envelopes.

        Known shapes:
        - {"result": {...}}
        - {"reponse": {...}}
        - {"response": {...}}
        - fisis style: {"result": {...}, "list": [...]}
        """
        if not isinstance(payload, dict):
            return payload
        if isinstance(payload.get("result"), (dict, list)):
            return payload.get("result")
        if isinstance(payload.get("reponse"), (dict, list)):
            return payload.get("reponse")
        if isinstance(payload.get("response"), (dict, list)):
            return payload.get("response")
        return payload

    @staticmethod
    def _as_float(value: Any) -> float | None:
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _as_int(value: Any) -> int | None:
        try:
            if value is None:
                return None
            if isinstance(value, float) and value.is_integer():
                return int(value)
            return int(str(value).replace(",", ""))
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _as_str(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            return value
        return str(value)

    @staticmethod
    def _pick_list(payload: Any, candidates: tuple[str, ...]) -> list[dict[str, Any]]:
        if isinstance(payload, list):
            return [item for item in payload if isinstance(item, dict)]
        if not isinstance(payload, dict):
            return []
        for key in candidates:
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
        return []

    @staticmethod
    def _extract_total(payload: dict[str, Any], fallback: int = 0) -> int:
        if not isinstance(payload, dict):
            return fallback
        for key in ("total_count", "totalCount", "total", "resultCnt", "cnt", "count"):
            value = payload.get(key)
            if value is not None and str(value) != "":
                normalized = FSSDataService._as_int(value)
                if normalized is not None:
                    return normalized
        return fallback

    @classmethod
    def _product_type_for_kind(cls, kind: ProductKind) -> ProductType:
        return cls.PRODUCT_KIND_TO_TYPE.get(kind, ProductType.DEPOSIT)

    # ---------- product services ----------
    def search_financial_companies(
        self,
        query: str | None = None,
        page: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
    ) -> FinancialCompanySearchResult:
        response = self.client.search_products(
            kind=ProductKind.OVERVIEW.value,
            query=query,
            page_no=page,
            size=size,
            top_fin_group_no=top_fin_group_no,
        )

        payload = self._unwrap(response)
        rows = self._pick_list(payload, ("baseList", "products", "companyList", "items", "result")) if isinstance(payload, dict) else []

        companies = self._coerce_companies(rows or [])
        total = self._extract_total(payload if isinstance(payload, dict) else {})
        if total == 0:
            total = len(companies)

        return FinancialCompanySearchResult(
            companies=companies,
            total=total,
            page=page,
            size=size,
            kind="financial_company",
            raw_endpoint="finlife_company_search",
        )


    def search_products(
        self,
        kind: ProductKind,
        query: str | None = None,
        page: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> ProductSearchResult:
        response = self.client.search_products(
            kind=kind.value,
            query=query,
            page_no=page,
            size=size,
            top_fin_group_no=top_fin_group_no,
            finance_cd=finance_cd,
            extra=extra,
        )

        payload = self._unwrap(response)

        product_type = self._product_type_for_kind(kind)
        normalized: list[SavingsProduct | DepositProduct]
        if isinstance(payload, dict) and isinstance(payload.get("baseList"), list):
            normalized = self._coerce_finlife_products(payload, product_type)
        else:
            rows = self._pick_list(payload, ("baseList", "products", "productList", "product", "items", "result")) if isinstance(payload, dict) else []
            normalized = self._coerce_products(rows or [], product_type)

        total = self._extract_total(payload if isinstance(payload, dict) else {})
        if total == 0:
            total = len(normalized)

        return ProductSearchResult(
            products=normalized,
            total=total,
            page=page,
            size=size,
            kind=kind.value,
            raw_endpoint=f"finlife_{kind.value}_search",
        )

    def search_savings(
        self,
        query: str | None = None,
        page: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
    ) -> ProductSearchResult:
        return self.search_products(ProductKind.SAVING, query=query, page=page, size=size, top_fin_group_no=top_fin_group_no, finance_cd=finance_cd)

    def search_deposits(
        self,
        query: str | None = None,
        page: int = 1,
        size: int = 20,
        top_fin_group_no: str = "020000",
        finance_cd: str | None = None,
    ) -> ProductSearchResult:
        return self.search_products(ProductKind.DEPOSIT, query=query, page=page, size=size, top_fin_group_no=top_fin_group_no, finance_cd=finance_cd)

    def _coerce_companies(self, items: list[dict[str, Any]]) -> list[FinancialCompany]:
        normalized: list[FinancialCompany] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            normalized.append(
                FinancialCompany(
                    company_code=self._as_str(item.get("fin_co_no") or item.get("financeCd") or item.get("company_cd") or item.get("id")),
                    company_name=self._as_str(item.get("kor_co_nm") or item.get("name") or item.get("companyName")) or "(unknown)",
                    branch_location=self._as_str(item.get("dcls_chrg_man") or item.get("branch") or item.get("address") or item.get("addr")),
                    city=self._as_str(item.get("ctg") or item.get("headquarter") or item.get("hq") or item.get("region")),
                    raw=item,
                )
            )
        return normalized


    def _coerce_products(self, items: list[dict[str, Any]], product_type: ProductType) -> list[SavingsProduct | DepositProduct]:
        normalized: list[SavingsProduct | DepositProduct] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            base = {
                "product_type": product_type,
                "product_name": item.get("name") or item.get("productName") or item.get("title") or item.get("fin_prdt_nm") or item.get("kor_co_nm") or "(unknown)",
                "bank_name": item.get("kor_co_nm") or item.get("bank") or item.get("bankName"),
                "rate": self._as_float(item.get("rate") or item.get("interestRate") or item.get("intr_rate2") or item.get("intr_rate") or item.get("dcltRate")),
                "term_months": self._as_int(item.get("term") or item.get("termMonths") or item.get("save_trm") or item.get("loan_lmt")),
                "currency": item.get("currency") or item.get("cur_cd") or "KRW",
                "source_key": self._as_str(item.get("fin_prdt_cd") or item.get("fin_co_no") or item.get("id") or item.get("productId"))
                or self._as_str(item.get("fin_co_no")),
                "raw": item,
            }

            if product_type == ProductType.SAVINGS:
                base["monthly_limit"] = self._as_int(item.get("monthlyLimit") or item.get("limit") or item.get("max_limit"))
                normalized.append(SavingsProduct(**base))
            else:
                base["min_deposit"] = self._as_int(item.get("minDeposit") or item.get("minimumDeposit") or item.get("min_limit"))
                normalized.append(DepositProduct(**base))

        return normalized

    def _coerce_finlife_products(self, payload: dict[str, Any], product_type: ProductType) -> list[SavingsProduct | DepositProduct]:
        base_list = payload.get("baseList") if isinstance(payload.get("baseList"), list) else []
        option_list = payload.get("optionList") if isinstance(payload.get("optionList"), list) else []

        # Group options by fin_prdt_cd so each product can pick representative option values.
        options_by_code: dict[str, list[dict[str, Any]]] = {}
        for opt in option_list:
            if not isinstance(opt, dict):
                continue
            code = self._as_str(opt.get("fin_prdt_cd"))
            if not code:
                continue
            options_by_code.setdefault(code, []).append(opt)

        normalized: list[SavingsProduct | DepositProduct] = []
        for base in base_list:
            if not isinstance(base, dict):
                continue
            code = self._as_str(base.get("fin_prdt_cd"))
            options = options_by_code.get(code or "", [])

            def _opt_float(field: str) -> float | None:
                vals = [self._as_float(o.get(field)) for o in options]
                vals = [v for v in vals if v is not None]
                return max(vals) if vals else None

            def _opt_int(field: str) -> int | None:
                vals = [self._as_int(o.get(field)) for o in options]
                vals = [v for v in vals if v is not None]
                return min(vals) if vals else None

            row = {
                **base,
                "intr_rate": _opt_float("intr_rate"),
                "intr_rate2": _opt_float("intr_rate2"),
                "save_trm": _opt_int("save_trm"),
            }

            products = self._coerce_products([row], product_type=product_type)
            normalized.extend(products)

        return normalized

    # ---------- statistics (fss.kr openApi JSP 기반) ----------
    def get_statistics(
        self,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> StatisticsResult:
        category = category or StatisticsCategory.FNNC_MRKT.value

        today = date.today()
        if not end_date:
            end_date = today.isoformat()
        if not start_date:
            start_date = today.replace(day=1).isoformat()

        response = self.client.get_statistics(
            category=category,
            params={
                "apiType": "json",
                "startDate": start_date,
                "endDate": end_date,
                "pageNo": 1,
            },
        )

        payload = self._unwrap(response)
        rows = self._pick_list(payload, ("result", "rows", "data", "list", "items"))

        items: list[FinancialStatistic] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            items.append(
                FinancialStatistic(
                    metric=self._as_str(row.get("metric") or row.get("name") or row.get("item_name") or "unknown_metric") or "unknown_metric",
                    value=row.get("value") or row.get("value1") or row.get("cnt") or 0,
                    unit=row.get("unit") or row.get("unit_nm") or None,
                    category=row.get("category") or row.get("korean_name") or row.get("apiNm") or category,
                    date=row.get("date") or row.get("stdr_dt") or row.get("base_de") or row.get("baseMm"),
                    region=row.get("region") or row.get("areaNm") or row.get("area") or row.get("regn_nm"),
                    raw=row,
                )
            )

        return StatisticsResult(
            statistics=items,
            as_of=self._as_str(payload.get("asOf") or payload.get("as_of") or payload.get("baseDt")) if isinstance(payload, dict) else None,
            category=category,
            raw_endpoint=category,
        )

    def get_guides(
        self,
        kind: str = GuideCategory.FCN_INFO.value,
        page: int = 1,
        size: int = 20,
        query: str | None = None,
    ) -> GuideResult:
        response = self.client.get_guides(
            kind=kind,
            params={
                "apiType": "json",
                "pageNo": page,
                "numOfRows": size,
                "searchSe": query,
            },
        )

        payload = self._unwrap(response)
        if isinstance(payload, dict) and payload.get("resultCode") in {"010", "011", "012", "013", "020", "021", "900"}:
            return GuideResult(guides=[], total=0, page=page, size=size, kind=kind, raw_endpoint=kind)

        rows = self._pick_list(payload, ("result", "rows", "data", "items", "list"))
        if not isinstance(rows, list):
            rows = []

        guides: list[FinancialGuide] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            guides.append(
                FinancialGuide(
                    guide_id=self._as_str(row.get("id") or row.get("sn") or row.get("guid")) or "",
                    title=self._as_str(row.get("title") or row.get("ttl")) or "(untitled)",
                    summary=self._as_str(row.get("summary") or row.get("cntn"))
                    or self._as_str(row.get("cont")),
                    category=self._as_str(row.get("category") or row.get("apiNm") or kind),
                    source_url=self._as_str(row.get("url") or row.get("detailUrl") or row.get("link")),
                    published_at=self._as_str(row.get("publishedAt") or row.get("date") or row.get("rgtrDt") or row.get("regDt")),
                    raw=row,
                )
            )

        total = self._extract_total(payload if isinstance(payload, dict) else {})
        if total == 0:
            total = len(guides)

        return GuideResult(
            guides=guides,
            total=total,
            page=page,
            size=size,
            kind=kind,
            raw_endpoint=kind,
        )

    # ---------- 금융통계정보 (FISIS) ----------
    def get_fisis_statistics(self, kind: FinancialStatisticsKind = FinancialStatisticsKind.STATISTICS_INFO_SEARCH, **params: Any) -> StatisticsResult:
        response = self.client.get_fisis_data(kind.value, params=params)
        payload = self._unwrap(response)

        # FISIS returns row list under key `list` for known APIs.
        rows = self._pick_list(payload, ("list", "rows", "result"))
        items: list[FinancialStatistic] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            # Generic mapping: keep financial value in `value`-style fields when present.
            metric = (
                row.get("list_no")
                or row.get("listNm")
                or row.get("list_nm")
                or row.get("account_nm")
                or row.get("accountName")
                or "metric"
            )
            metric = self._as_str(metric) or "metric"
            value = row.get("value") or row.get("val") or row.get("a") or row.get("b") or row.get("earnRate") or row.get("value1")
            if isinstance(value, str) and value.strip() == "-":
                value = None
            items.append(
                FinancialStatistic(
                    metric=metric,
                    value=value if value is not None else 0,
                    unit=(
                        row.get("unit")
                        or row.get("unit_nm")
                        or row.get("currency")
                        if isinstance(row, dict)
                        else None
                    ),
                    category=kind.value,
                    date=self._as_str(row.get("base_month") or row.get("base_mm") or row.get("date") or row.get("baseDt")),
                    region=self._as_str(row.get("finance_cd") or row.get("financeNm") or row.get("finance_nm"))
                    or self._as_str(row.get("account_cd"))
                    or None,
                    raw=row,
                )
            )

        return StatisticsResult(
            statistics=items,
            as_of=self._as_str(payload.get("base_month") if isinstance(payload, dict) else None)
            if isinstance(payload, dict)
            else None,
            category=kind.value,
            raw_endpoint=kind.value,
        )

    def get_fisis_company_search(self, part_div: str, finance_cd: str | None = None) -> PensionQueryResult:
        """Expose FISIS 회사 조회 to help chaining financeCd for statistics calls."""
        response = self.client.get_fisis_data("companySearch", params={"partDiv": part_div, "financeCd": finance_cd, "lang": "kr"})
        payload = self._unwrap(response)
        rows = self._pick_list(payload, ("list", "rows", "result"))
        items = [
            PensionItem(
                title=self._as_str(row.get("finance_cd") or row.get("financeNm") or row.get("finance_nm") or "(unknown)"),
                value=self._as_str(row.get("finance_path") or row.get("financeCd") or ""),
                organization=self._as_str(row.get("finance_nm") or row.get("financeNm")),
                date=self._as_str(row.get("date") or payload.get("date") if isinstance(payload, dict) else None),
                raw=row,
            )
            for row in rows
            if isinstance(row, dict)
        ]
        total = self._extract_total(payload if isinstance(payload, dict) else {}) or len(items)
        return PensionQueryResult(items=items, total=total, category="companySearch", raw_endpoint="companySearch")

    # ---------- 통합연금포털 ----------
    def get_lifeplan_data(
        self,
        kind: PensionKind,
        params: dict[str, Any] | None = None,
        *,
        page: int = 1,
        size: int = 20,
    ) -> PensionQueryResult:
        response = self.client.get_lifeplan_data(kind.value, params=params or {})
        payload = self._unwrap(response)
        rows = self._pick_list(payload, ("list", "rows", "items", "data", "result"))

        items = [
            PensionItem(
                title=self._as_str(row.get("company") or row.get("product") or row.get("productName") or row.get("business") or "(unknown)"),
                value=self._as_str(row.get("earnRate") or row.get("reserve") or row.get("feeRate1") or row.get("avgEarnRate3") or row.get("rate") or 0),
                organization=self._as_str(row.get("area") or row.get("systemType") or row.get("sysType") or row.get("finance_cd") or row.get("financeCd")),
                date=self._as_str(row.get("baseYear") or row.get("baseYm") or row.get("baseDate") or row.get("regDt") or row.get("reportDate")),
                raw=row,
            )
            for row in rows
            if isinstance(row, dict)
        ]

        total = self._extract_total(payload if isinstance(payload, dict) else {}) or len(items)
        return PensionQueryResult(
            items=items,
            total=total,
            category=kind.value,
            page=page,
            size=size,
            raw_endpoint=kind.value,
        )
