"""SEC EDGAR data fetcher for US stocks."""

from __future__ import annotations

from datetime import date, timedelta

import httpx
from loguru import logger

from stocksage.config.models import FinancialStatement
from stocksage.config.settings import get_settings
from stocksage.utils.cache import TTL_FILINGS, cached

SEC_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"

GAAP_TAGS = {
    "income_statement": {
        "Revenues": ("Revenue", "3.01"),
        "RevenueFromContractWithCustomerExcludingAssessedTax": ("Revenue", "3.01"),
        "GrossProfit": ("Gross Profit", "3.03"),
        "OperatingIncomeLoss": ("EBIT", "3.05"),
        "NetIncomeLoss": ("Net Income", "3.11"),
        "EarningsPerShareBasic": ("EPS Basic", "3.99.01"),
        "EarningsPerShareDiluted": ("EPS Diluted", "3.99.02"),
    },
    "balance_sheet": {
        "Assets": ("Total Assets", "1"),
        "StockholdersEquity": ("Shareholders Equity", "2.03"),
        "LongTermDebt": ("Long-term Debt", "2.01.04"),
        "LongTermDebtNoncurrent": ("Long-term Debt", "2.01.04"),
        "CurrentAssets": ("Current Assets", "1.01"),
        "CurrentLiabilities": ("Current Liabilities", "2.01"),
    },
    "cash_flow": {
        "NetCashProvidedByUsedInOperatingActivities": ("Operating Cash Flow", "6.01"),
        "NetCashProvidedByUsedInInvestingActivities": ("Investing Cash Flow", "6.02"),
        "NetCashProvidedByUsedInFinancingActivities": ("Financing Cash Flow", "6.03"),
        "PaymentsOfDividends": ("Dividends Paid", "6.03.05"),
        "PaymentsToAcquirePropertyPlantAndEquipment": ("CapEx", "6.02.01"),
    },
}

FORM_PERIOD_MAP = {
    "10-K": "annual",
    "10-K/A": "annual",
    "10-Q": "quarterly",
    "10-Q/A": "quarterly",
}


def _pad_cik(cik: str) -> str:
    return cik.lstrip("0").zfill(10)


def _get_headers() -> dict[str, str]:
    settings = get_settings()
    return {
        "User-Agent": settings.sec_user_agent,
        "Accept": "application/json",
    }


@cached(ttl=TTL_FILINGS)
async def fetch_sec_statements(
    cik: str,
    years_back: int = 5,
) -> list[FinancialStatement]:
    """Fetch financial statements from SEC EDGAR."""
    padded = _pad_cik(cik)
    url = SEC_FACTS_URL.format(cik=padded)
    statements: list[FinancialStatement] = []
    cutoff = date.today() - timedelta(days=years_back * 365)

    async with httpx.AsyncClient(timeout=30.0, headers=_get_headers()) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            logger.warning(f"Failed to fetch SEC facts for CIK {cik}: {e}")
            return statements

    facts = data.get("facts", {}).get("us-gaap", {})

    for stmt_type, tags in GAAP_TAGS.items():
        for tag_name, (account_name, account_code) in tags.items():
            tag_data = facts.get(tag_name, {})
            units = tag_data.get("units", {})

            unit_key = "USD" if "USD" in units else next(iter(units), None)
            if unit_key is None:
                continue

            for entry in units[unit_key]:
                form = entry.get("form", "")
                period_type = FORM_PERIOD_MAP.get(form)
                if period_type is None:
                    continue

                end_str = entry.get("end", "")
                try:
                    period_end = date.fromisoformat(end_str)
                except (ValueError, TypeError):
                    continue

                if period_end < cutoff:
                    continue

                value = entry.get("val")
                if value is None:
                    continue

                statements.append(
                    FinancialStatement(
                        account_code=account_code,
                        account_name=account_name,
                        value=float(value),
                        currency="USD",
                        period_end=period_end,
                        period_type=period_type,
                        statement_type=stmt_type,
                    )
                )

    logger.info(f"SEC: fetched {len(statements)} statements for CIK {cik}")
    return statements


@cached(ttl=TTL_FILINGS)
async def fetch_sec_company_info(cik: str) -> dict:
    """Fetch company info from SEC submissions."""
    padded = _pad_cik(cik)
    url = SEC_SUBMISSIONS_URL.format(cik=padded)

    async with httpx.AsyncClient(timeout=30.0, headers=_get_headers()) as client:
        try:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            logger.warning(f"Failed to fetch SEC submissions for CIK {cik}: {e}")
            return {}

    return {
        "name": data.get("name", ""),
        "ticker": ",".join(data.get("tickers", [])),
        "sic": data.get("sic", ""),
        "sic_description": data.get("sicDescription", ""),
        "fiscal_year_end": data.get("fiscalYearEnd", ""),
        "state": data.get("stateOfIncorporation", ""),
    }
