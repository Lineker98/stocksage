"""Fundamental analysis - profitability, leverage, liquidity, cash flow metrics."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from loguru import logger

from stocksage.config.models import FinancialData, FinancialStatement

# CVM account code mapping
ACCOUNT_MAP = {
    "revenue": ["3.01"],
    "gross_profit": ["3.03"],
    "ebit": ["3.05"],
    "net_income": ["3.11"],
    "total_assets": ["1"],
    "current_assets": ["1.01"],
    "current_liabilities": ["2.01"],
    "equity": ["2.03"],
    "long_term_debt": ["2.01.04"],
    "operating_cf": ["6.01"],
    "investing_cf": ["6.02"],
    "capex": ["6.02.01"],
}


def _get_latest(
    statements: list[FinancialStatement],
    codes: list[str],
    period_type: str = "annual",
    n: int = 1,
) -> list[tuple[float, str]]:
    """Get the N most recent values for given account codes."""
    matching = [
        s for s in statements if s.account_code in codes and s.period_type == period_type
    ]
    matching.sort(key=lambda s: s.period_end, reverse=True)

    seen_periods = set()
    results = []
    for s in matching:
        period_key = str(s.period_end)
        if period_key not in seen_periods:
            seen_periods.add(period_key)
            results.append((s.value, period_key))
            if len(results) >= n:
                break
    return results


def _safe_div(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or b == 0:
        return None
    return a / b


def _get_value(data: FinancialData, codes: list[str], period_type: str = "annual") -> float | None:
    vals = _get_latest(data.statements, codes, period_type, n=1)
    return vals[0][0] if vals else None


def analyze_fundamental(data: FinancialData) -> dict[str, Any]:
    """Run fundamental analysis on financial data."""
    results: dict[str, Any] = {}

    revenue = _get_value(data, ACCOUNT_MAP["revenue"])
    gross_profit = _get_value(data, ACCOUNT_MAP["gross_profit"])
    ebit = _get_value(data, ACCOUNT_MAP["ebit"])
    net_income = _get_value(data, ACCOUNT_MAP["net_income"])
    total_assets = _get_value(data, ACCOUNT_MAP["total_assets"])
    current_assets = _get_value(data, ACCOUNT_MAP["current_assets"])
    current_liabilities = _get_value(data, ACCOUNT_MAP["current_liabilities"])
    equity = _get_value(data, ACCOUNT_MAP["equity"])
    long_term_debt = _get_value(data, ACCOUNT_MAP["long_term_debt"])
    operating_cf = _get_value(data, ACCOUNT_MAP["operating_cf"])
    capex = _get_value(data, ACCOUNT_MAP["capex"])

    # Profitability
    results["gross_margin"] = _safe_div(gross_profit, revenue)
    results["operating_margin"] = _safe_div(ebit, revenue)
    results["net_margin"] = _safe_div(net_income, revenue)
    results["roe"] = _safe_div(net_income, equity)
    results["roa"] = _safe_div(net_income, total_assets)

    # ROIC = EBIT * (1 - tax_rate) / (Equity + LT Debt)
    if ebit and equity:
        invested_capital = equity + (long_term_debt or 0)
        tax_rate = 0.34 if data.market.value == "BR" else 0.21
        nopat = ebit * (1 - tax_rate)
        results["roic"] = _safe_div(nopat, invested_capital)
    else:
        results["roic"] = None

    # Leverage
    results["debt_to_equity"] = _safe_div(long_term_debt, equity)
    if ebit and long_term_debt:
        ebitda_approx = ebit * 1.15  # rough approximation
        results["net_debt_to_ebitda"] = _safe_div(long_term_debt, ebitda_approx)
    else:
        results["net_debt_to_ebitda"] = None

    # Liquidity
    results["current_ratio"] = _safe_div(current_assets, current_liabilities)

    # Cash flow
    fcf = None
    if operating_cf is not None:
        capex_val = abs(capex) if capex else 0
        fcf = operating_cf - capex_val
    results["fcf"] = fcf
    results["fcf_to_revenue"] = _safe_div(fcf, revenue)
    results["operating_cf"] = operating_cf
    results["cf_vs_net_income"] = _safe_div(operating_cf, net_income) if net_income and net_income != 0 else None

    # Per-share metrics
    shares = data.shares_outstanding
    if shares and shares > 0:
        results["eps"] = _safe_div(net_income, shares)
        results["bvps"] = _safe_div(equity, shares)
        if data.dividend_history:
            # Sum last year dividends
            from datetime import date, timedelta

            one_year_ago = date.today() - timedelta(days=365)
            recent_divs = [
                d["dividend"]
                for d in data.dividend_history
                if d.get("date", "") >= one_year_ago.isoformat()
            ]
            results["dps"] = sum(recent_divs) if recent_divs else None
        else:
            results["dps"] = None
    else:
        results["eps"] = data.extra_info.get("trailingEps")
        results["bvps"] = data.extra_info.get("bookValue")
        results["dps"] = None

    # Revenue and earnings CAGR
    revenue_history = _get_latest(data.statements, ACCOUNT_MAP["revenue"], "annual", n=6)
    if len(revenue_history) >= 2:
        latest_rev = revenue_history[0][0]
        oldest_rev = revenue_history[-1][0]
        years = len(revenue_history) - 1
        if oldest_rev and oldest_rev > 0 and latest_rev > 0:
            results["revenue_cagr"] = (latest_rev / oldest_rev) ** (1 / years) - 1
        else:
            results["revenue_cagr"] = None
    else:
        results["revenue_cagr"] = None

    ni_history = _get_latest(data.statements, ACCOUNT_MAP["net_income"], "annual", n=6)
    if len(ni_history) >= 2:
        latest_ni = ni_history[0][0]
        oldest_ni = ni_history[-1][0]
        years = len(ni_history) - 1
        if oldest_ni and oldest_ni > 0 and latest_ni > 0:
            results["earnings_cagr"] = (latest_ni / oldest_ni) ** (1 / years) - 1
        else:
            results["earnings_cagr"] = None
    else:
        results["earnings_cagr"] = None

    # Raw values for other modules
    results["revenue"] = revenue
    results["net_income"] = net_income
    results["total_assets"] = total_assets
    results["equity"] = equity
    results["long_term_debt"] = long_term_debt
    results["current_price"] = data.current_price
    results["market_cap"] = data.market_cap
    results["shares_outstanding"] = shares

    logger.info(f"Fundamental analysis complete for {data.ticker}")
    return results
