"""CVM (Brazilian Securities Commission) data fetcher."""

from __future__ import annotations

import io
import zipfile
from datetime import date

import httpx
import pandas as pd
from loguru import logger

from stocksage.config.models import FinancialStatement
from stocksage.utils.cache import TTL_FILINGS, cached

CVM_BASE = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC"

STATEMENT_MAP = {
    "BPA_con": ("balance_sheet", "assets"),
    "BPP_con": ("balance_sheet", "liabilities"),
    "DRE_con": ("income_statement", "income"),
    "DFC_MI_con": ("cash_flow", "cash_flow"),
}


@cached(ttl=TTL_FILINGS)
async def fetch_cvm_statements(
    cvm_code: int,
    years: list[int] | None = None,
    include_quarterly: bool = True,
) -> list[FinancialStatement]:
    """Fetch financial statements from CVM for a Brazilian company."""
    if years is None:
        current_year = date.today().year
        years = list(range(current_year - 5, current_year + 1))

    statements: list[FinancialStatement] = []

    async with httpx.AsyncClient(timeout=60.0) as client:
        for year in years:
            # Annual statements (DFP)
            url = f"{CVM_BASE}/DFP/DADOS/dfp_cia_aberta_{year}.zip"
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    parsed = _parse_cvm_zip(resp.content, cvm_code, "annual")
                    statements.extend(parsed)
            except Exception as e:
                logger.warning(f"Failed to fetch CVM DFP {year}: {e}")

            # Quarterly statements (ITR)
            if include_quarterly:
                url = f"{CVM_BASE}/ITR/DADOS/itr_cia_aberta_{year}.zip"
                try:
                    resp = await client.get(url)
                    if resp.status_code == 200:
                        parsed = _parse_cvm_zip(resp.content, cvm_code, "quarterly")
                        statements.extend(parsed)
                except Exception as e:
                    logger.warning(f"Failed to fetch CVM ITR {year}: {e}")

    logger.info(f"CVM: fetched {len(statements)} statements for code {cvm_code}")
    return statements


def _parse_cvm_zip(
    zip_bytes: bytes, cvm_code: int, period_type: str
) -> list[FinancialStatement]:
    """Parse a CVM ZIP file and extract statements for a specific company."""
    statements: list[FinancialStatement] = []

    try:
        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
            for name in zf.namelist():
                if not name.endswith(".csv"):
                    continue

                stmt_key = None
                for key in STATEMENT_MAP:
                    if key in name:
                        stmt_key = key
                        break

                if stmt_key is None:
                    continue

                statement_type = STATEMENT_MAP[stmt_key][0]

                with zf.open(name) as f:
                    try:
                        df = pd.read_csv(f, sep=";", encoding="iso-8859-1", dtype=str)
                    except Exception as e:
                        logger.warning(f"Failed to parse CSV {name}: {e}")
                        continue

                if "CD_CVM" not in df.columns:
                    continue

                df["CD_CVM"] = pd.to_numeric(df["CD_CVM"], errors="coerce")
                df = df[df["CD_CVM"] == cvm_code]

                if df.empty:
                    continue

                if "VL_CONTA" in df.columns:
                    df["VL_CONTA"] = pd.to_numeric(df["VL_CONTA"], errors="coerce")

                if "VERSAO" in df.columns:
                    df["VERSAO"] = pd.to_numeric(df["VERSAO"], errors="coerce")
                    idx = df.groupby(["CD_CONTA", "DT_FIM_EXERC"])["VERSAO"].idxmax()
                    df = df.loc[idx]

                for _, row in df.iterrows():
                    try:
                        # CVM DFP/ITR files report VL_CONTA in R$ thousands (mil reais)
                        value = float(row.get("VL_CONTA", 0) or 0) * 1000
                        period_end = pd.to_datetime(row["DT_FIM_EXERC"]).date()
                        statements.append(
                            FinancialStatement(
                                account_code=str(row.get("CD_CONTA", "")),
                                account_name=str(row.get("DS_CONTA", "")),
                                value=value,
                                currency="BRL",
                                period_end=period_end,
                                period_type=period_type,
                                statement_type=statement_type,
                            )
                        )
                    except Exception:
                        continue

    except zipfile.BadZipFile:
        logger.warning("Invalid ZIP file from CVM")
    except Exception as e:
        logger.warning(f"Error parsing CVM ZIP: {e}")

    return statements
