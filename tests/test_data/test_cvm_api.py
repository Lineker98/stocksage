"""Tests for CVM API data fetcher."""

from __future__ import annotations

import io
import zipfile

import pytest
import respx
from httpx import Response

from stocksage.data.cvm_api import _parse_cvm_zip, fetch_cvm_statements


def _make_cvm_csv(cvm_code: int = 9512) -> str:
    """Create a sample CVM CSV content."""
    header = "CD_CVM;DT_FIM_EXERC;VERSAO;CD_CONTA;DS_CONTA;VL_CONTA;ST_CONTA_FIXA"
    rows = [
        f"{cvm_code};2024-12-31;1;3.01;Receita de Venda;100000000;S",
        f"{cvm_code};2024-12-31;1;3.03;Resultado Bruto;40000000;S",
        f"{cvm_code};2024-12-31;1;3.05;EBIT;25000000;S",
        f"{cvm_code};2024-12-31;1;3.11;Lucro Liquido;15000000;S",
        f"{cvm_code};2024-12-31;2;3.01;Receita de Venda;100500000;S",  # Higher version
        "99999;2024-12-31;1;3.01;Other Company;999999;S",  # Different company
    ]
    return header + "\n" + "\n".join(rows)


def _make_cvm_zip(cvm_code: int = 9512) -> bytes:
    """Create a sample CVM ZIP file with CSV inside."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        csv_content = _make_cvm_csv(cvm_code)
        zf.writestr("dfp_cia_aberta_DRE_con_2024.csv", csv_content)
    return buf.getvalue()


class TestParseCvmZip:
    def test_parse_filters_by_cvm_code(self):
        zip_bytes = _make_cvm_zip(9512)
        statements = _parse_cvm_zip(zip_bytes, 9512, "annual")
        # Should not include the "99999" company
        assert all(s.account_code != "Other Company" for s in statements)
        assert len(statements) > 0

    def test_parse_keeps_highest_version(self):
        zip_bytes = _make_cvm_zip(9512)
        statements = _parse_cvm_zip(zip_bytes, 9512, "annual")
        # Account 3.01 should have version 2 value (100500000 in CSV * 1000 = 100500000000)
        revenue = [s for s in statements if s.account_code == "3.01"]
        assert len(revenue) == 1
        assert revenue[0].value == 100500000 * 1000

    def test_parse_bad_zip(self):
        statements = _parse_cvm_zip(b"not a zip", 9512, "annual")
        assert statements == []

    def test_parse_sets_period_type(self):
        zip_bytes = _make_cvm_zip(9512)
        statements = _parse_cvm_zip(zip_bytes, 9512, "quarterly")
        assert all(s.period_type == "quarterly" for s in statements)

    def test_parse_unknown_cvm_returns_empty(self):
        zip_bytes = _make_cvm_zip(9512)
        statements = _parse_cvm_zip(zip_bytes, 11111, "annual")
        assert statements == []


@respx.mock
@pytest.mark.asyncio
async def test_fetch_cvm_statements_success():
    zip_bytes = _make_cvm_zip(9512)
    respx.get("https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2024.zip").mock(
        return_value=Response(200, content=zip_bytes)
    )
    # Mock quarterly too (404)
    respx.get("https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2024.zip").mock(
        return_value=Response(404)
    )

    statements = await fetch_cvm_statements(cvm_code=9512, years=[2024], include_quarterly=True)
    assert len(statements) > 0
    assert statements[0].currency == "BRL"


@respx.mock
@pytest.mark.asyncio
async def test_fetch_cvm_statements_http_error():
    respx.get("https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_2024.zip").mock(
        return_value=Response(500)
    )
    respx.get("https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/itr_cia_aberta_2024.zip").mock(
        return_value=Response(500)
    )

    statements = await fetch_cvm_statements(cvm_code=9512, years=[2024])
    assert statements == []
