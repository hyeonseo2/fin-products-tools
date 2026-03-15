from __future__ import annotations

from typing import Any, Optional

import typer

from fss_tools.config import get_settings
from fss_tools.clients import FSSApiClient
from fss_tools.models import ProductKind
from fss_tools.services import FSSDataService
from fss_tools.utils import to_json, to_table

app = typer.Typer(help="Fin Products API CLI")


@app.callback()
def main(
    ctx: typer.Context,
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output format: json or table"),
) -> None:
    """Shared options for all commands."""
    ctx.obj = {"output": output}


def _service() -> FSSDataService:
    settings = get_settings()
    if not settings.has_api_key:
        typer.echo("Warning: FSS_API_KEY is not set. Requests will likely fail with auth errors.", err=True)
    return FSSDataService(FSSApiClient(settings))


def _format_output(payload: Any, output: Optional[str] = None) -> str:
    settings = get_settings()
    fmt = (output or settings.output_format or "table").lower()
    if fmt == "json":
        return to_json(payload)
    return to_table(payload)


def _get_output(ctx: Optional[typer.Context]) -> Optional[str]:
    if ctx and ctx.obj:
        return ctx.obj.get("output")
    return None


@app.command()
def search_financial_company(
    ctx: typer.Context,
    query: str = typer.Argument(..., help="회사명/키워드"),
    page: int = typer.Option(1, help="Page number"),
    size: int = typer.Option(20, help="Items per page"),
    top_group: str = typer.Option("020000", help="Top financial group code (e.g. 020000 bank, 030200 card, 030300 savings bank)"),
) -> None:
    """Find financial companies and retrieve code for filtering product search."""
    result = _service().search_financial_companies(query=query, page=page, size=size, top_fin_group_no=top_group)
    typer.echo(_format_output(result, _get_output(ctx)))


@app.command()
def products(
    ctx: typer.Context,
    kind: ProductKind = typer.Option(
        ProductKind.SAVING,
        "--kind",
        "-k",
        case_sensitive=False,
        help="saving, deposit, pension_saving, mortgage, jeonse, personal_loan",
    ),
    q: Optional[str] = typer.Option(None, "--query", "-q", help="Search text"),
    company_code: Optional[str] = typer.Option(
        None,
        "--company-code",
        "--finance-code",
        help="Optional 금융사 코드 (있으면 해당 회사로 필터)",
    ),
    page: int = typer.Option(1, help="Page number"),
    size: int = typer.Option(20, help="Items per page"),
    top_group: str = typer.Option("020000", help="Top financial group code (e.g. 020000 bank, 030200 card, 030300 savings bank)"),
) -> None:
    """Search supported finlife products API categories.

    Supported categories:
    - saving: 적금
    - deposit: 정기예금
    - pension_saving: 연금저축
    - mortgage: 주택담보대출
    - jeonse: 전세자금대출
    - personal_loan: 개인신용대출
    """
    if kind == ProductKind.OVERVIEW:
        typer.echo("ERROR: `overview` is not supported in this CLI mode.", err=True)
        raise typer.Exit(code=1)

    result = _service().search_products(
        kind=kind,
        query=q,
        page=page,
        size=size,
        top_fin_group_no=top_group,
        finance_cd=company_code,
    )
    typer.echo(_format_output(result, _get_output(ctx)))


if __name__ == "__main__":
    app()
