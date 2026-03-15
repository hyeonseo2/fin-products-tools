from __future__ import annotations

from fss_tools.models import ProductKind
from fss_tools.services.data_service import PensionKind, FinancialStatisticsKind


def test_search_savings_normalizes(service):
    result = service.search_savings()
    assert result.total == 1
    assert result.products[0].product_name == "A"
    assert result.products[0].bank_name == "NH농협"
    assert result.products[0].rate == 2.1


def test_search_products_saving_kind(service):
    result = service.search_products(ProductKind.SAVING)
    assert result.kind == ProductKind.SAVING.value
    assert result.products[0].product_name == "A"


def test_search_deposits_normalizes(service):
    result = service.search_deposits()
    assert result.total == 1
    assert result.products[0].product_type == "deposit"
    assert result.products[0].product_name == "B"


def test_search_companies(service):
    result = service.search_financial_companies(query="은행")
    assert result.total == 2
    assert result.companies[0].company_name == "국민은행"
    assert result.companies[0].company_code == "001"


def test_statistics_shape(service):
    result = service.get_statistics(category="all")
    assert result.statistics[0].metric == "new_accounts"
    assert result.statistics[0].value == 10


def test_guides_shape(service):
    result = service.get_guides()
    assert result.total == 1
    assert result.guides[0].guide_id == "G1"
    assert result.guides[0].title == "가이드 1"


def test_fisis_statistics_shape(service):
    result = service.get_fisis_statistics(FinancialStatisticsKind.STATISTICS_INFO_SEARCH, financeCd="0010927", listNo="SA001")
    assert result.category == "statisticsInfoSearch"
    assert result.statistics[0].metric == "SA001"


def test_lifeplan_shape(service):
    result = service.get_lifeplan_data(PensionKind.PS_CORP_LIST)
    assert result.total == 1
    assert result.items[0].title == "연금저축사 A"
