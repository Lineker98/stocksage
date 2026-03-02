"""Quarterly trend analysis."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from loguru import logger

from stocksage.config.models import FinancialData
from stocksage.analysis.fundamental import ACCOUNT_MAP


def analyze_quarterly(data: FinancialData, lookback: int = 8) -> dict[str, Any]:
    """Analyze quarterly trends for revenue and earnings."""
    results: dict[str, Any] = {"quarters": []}

    # Get quarterly statements
    quarterly = [s for s in data.statements if s.period_type == "quarterly"]
    if not quarterly:
        logger.info(f"No quarterly data for {data.ticker}")
        return results

    # Group by period_end
    by_period: dict[str, dict[str, float]] = defaultdict(dict)
    for s in quarterly:
        key = s.period_end.isoformat()
        if s.account_code in ACCOUNT_MAP["revenue"]:
            by_period[key]["revenue"] = s.value
        elif s.account_code in ACCOUNT_MAP["net_income"]:
            by_period[key]["net_income"] = s.value
        elif s.account_code in ACCOUNT_MAP["gross_profit"]:
            by_period[key]["gross_profit"] = s.value
        elif s.account_code in ACCOUNT_MAP["ebit"]:
            by_period[key]["ebit"] = s.value

    sorted_periods = sorted(by_period.keys(), reverse=True)[:lookback]

    quarters = []
    for period in sorted_periods:
        q = {"period": period, **by_period[period]}
        quarters.append(q)

    results["quarters"] = quarters

    # QoQ and YoY growth
    if len(quarters) >= 2:
        curr = quarters[0]
        prev = quarters[1]
        if curr.get("revenue") and prev.get("revenue") and prev["revenue"] != 0:
            results["revenue_qoq"] = (curr["revenue"] - prev["revenue"]) / abs(prev["revenue"])
        if curr.get("net_income") and prev.get("net_income") and prev["net_income"] != 0:
            results["earnings_qoq"] = (curr["net_income"] - prev["net_income"]) / abs(prev["net_income"])

    if len(quarters) >= 5:
        curr = quarters[0]
        yoy = quarters[4]  # 4 quarters back
        if curr.get("revenue") and yoy.get("revenue") and yoy["revenue"] != 0:
            results["revenue_yoy"] = (curr["revenue"] - yoy["revenue"]) / abs(yoy["revenue"])
        if curr.get("net_income") and yoy.get("net_income") and yoy["net_income"] != 0:
            results["earnings_yoy"] = (curr["net_income"] - yoy["net_income"]) / abs(yoy["net_income"])

    # Latest quarter summary
    if quarters:
        latest = quarters[0]
        results["latest_quarter"] = latest

    logger.info(f"Quarterly analysis complete for {data.ticker}: {len(quarters)} quarters")
    return results
