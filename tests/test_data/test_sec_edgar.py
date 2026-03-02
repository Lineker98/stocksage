"""Tests for SEC EDGAR data fetcher."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from stocksage.data.sec_edgar import fetch_sec_company_info, fetch_sec_statements

SAMPLE_FACTS = {
    "cik": 320193,
    "entityName": "Apple Inc.",
    "facts": {
        "us-gaap": {
            "Revenues": {
                "label": "Revenues",
                "units": {
                    "USD": [
                        {
                            "end": "2024-09-28",
                            "val": 391035000000,
                            "form": "10-K",
                            "filed": "2024-11-01",
                        },
                        {
                            "end": "2024-06-29",
                            "val": 85777000000,
                            "form": "10-Q",
                            "filed": "2024-08-02",
                        },
                    ]
                },
            },
            "NetIncomeLoss": {
                "label": "Net Income",
                "units": {
                    "USD": [
                        {
                            "end": "2024-09-28",
                            "val": 93736000000,
                            "form": "10-K",
                            "filed": "2024-11-01",
                        },
                    ]
                },
            },
            "Assets": {
                "label": "Total Assets",
                "units": {
                    "USD": [
                        {
                            "end": "2024-09-28",
                            "val": 364980000000,
                            "form": "10-K",
                            "filed": "2024-11-01",
                        },
                    ]
                },
            },
        }
    },
}

SAMPLE_SUBMISSIONS = {
    "cik": "320193",
    "name": "Apple Inc.",
    "tickers": ["AAPL"],
    "sic": "3571",
    "sicDescription": "Electronic Computers",
    "fiscalYearEnd": "0928",
    "stateOfIncorporation": "CA",
}


@respx.mock
@pytest.mark.asyncio
async def test_fetch_sec_statements():
    respx.get("https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json").mock(
        return_value=Response(200, json=SAMPLE_FACTS)
    )

    statements = await fetch_sec_statements("0000320193", years_back=5)
    assert len(statements) > 0

    revenues = [s for s in statements if s.account_code == "3.01"]
    assert len(revenues) >= 1
    assert revenues[0].currency == "USD"

    annuals = [s for s in statements if s.period_type == "annual"]
    assert len(annuals) >= 1


@respx.mock
@pytest.mark.asyncio
async def test_fetch_sec_statements_error():
    respx.get("https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json").mock(
        return_value=Response(404)
    )

    statements = await fetch_sec_statements("0000320193")
    assert statements == []


@respx.mock
@pytest.mark.asyncio
async def test_fetch_sec_company_info():
    respx.get("https://data.sec.gov/submissions/CIK0000320193.json").mock(
        return_value=Response(200, json=SAMPLE_SUBMISSIONS)
    )

    info = await fetch_sec_company_info("0000320193")
    assert info["name"] == "Apple Inc."
    assert "AAPL" in info["ticker"]


@respx.mock
@pytest.mark.asyncio
async def test_fetch_sec_company_info_error():
    # Use a different CIK to avoid cache hit from the success test
    respx.get("https://data.sec.gov/submissions/CIK0000999999.json").mock(
        return_value=Response(500)
    )

    info = await fetch_sec_company_info("0000999999")
    assert info == {}
