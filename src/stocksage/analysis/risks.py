"""Risk and strength assessment."""

from __future__ import annotations

from typing import Any

from loguru import logger

from stocksage.config.models import FinancialData


def analyze_risks(
    data: FinancialData,
    fundamental: dict[str, Any],
    quarterly: dict[str, Any],
) -> tuple[list[str], list[str]]:
    """Identify risks and strengths based on financial metrics."""
    risks: list[str] = []
    strengths: list[str] = []

    # Debt levels
    d2e = fundamental.get("debt_to_equity")
    if d2e is not None:
        if d2e > 2.0:
            risks.append(f"Very high leverage (D/E: {d2e:.2f})")
        elif d2e > 1.0:
            risks.append(f"Elevated debt levels (D/E: {d2e:.2f})")
        elif d2e < 0.3:
            strengths.append(f"Conservative balance sheet (D/E: {d2e:.2f})")

    # Cash flow
    fcf = fundamental.get("fcf")
    if fcf is not None:
        if fcf < 0:
            risks.append("Negative free cash flow")
        elif fcf > 0:
            fcf_rev = fundamental.get("fcf_to_revenue")
            if fcf_rev and fcf_rev > 0.15:
                strengths.append(f"Strong free cash flow generation ({fcf_rev:.1%} of revenue)")
            elif fcf_rev and fcf_rev > 0:
                strengths.append("Positive free cash flow")

    # Profitability
    roe = fundamental.get("roe")
    if roe is not None:
        if roe > 0.20:
            strengths.append(f"Excellent return on equity ({roe:.1%})")
        elif roe > 0.15:
            strengths.append(f"Strong return on equity ({roe:.1%})")
        elif roe < 0:
            risks.append("Negative return on equity")
        elif roe < 0.05:
            risks.append(f"Low return on equity ({roe:.1%})")

    net_margin = fundamental.get("net_margin")
    if net_margin is not None:
        if net_margin < 0:
            risks.append("Company is unprofitable (negative net margin)")
        elif net_margin < 0.03:
            risks.append(f"Very thin margins ({net_margin:.1%})")
        elif net_margin > 0.20:
            strengths.append(f"High profit margins ({net_margin:.1%})")

    # Growth
    rev_cagr = fundamental.get("revenue_cagr")
    if rev_cagr is not None:
        if rev_cagr < -0.05:
            risks.append(f"Declining revenue (CAGR: {rev_cagr:.1%})")
        elif rev_cagr > 0.10:
            strengths.append(f"Strong revenue growth (CAGR: {rev_cagr:.1%})")

    earn_cagr = fundamental.get("earnings_cagr")
    if earn_cagr is not None:
        if earn_cagr < -0.10:
            risks.append(f"Declining earnings (CAGR: {earn_cagr:.1%})")
        elif earn_cagr > 0.15:
            strengths.append(f"Strong earnings growth (CAGR: {earn_cagr:.1%})")

    # Liquidity
    current_ratio = fundamental.get("current_ratio")
    if current_ratio is not None:
        if current_ratio < 1.0:
            risks.append(f"Low liquidity (current ratio: {current_ratio:.2f})")
        elif current_ratio > 2.0:
            strengths.append(f"Strong liquidity position (current ratio: {current_ratio:.2f})")

    # Quarterly trends
    rev_yoy = quarterly.get("revenue_yoy")
    if rev_yoy is not None and rev_yoy < -0.10:
        risks.append(f"Revenue declining year-over-year ({rev_yoy:.1%})")

    earn_yoy = quarterly.get("earnings_yoy")
    if earn_yoy is not None and earn_yoy < -0.20:
        risks.append(f"Earnings declining sharply year-over-year ({earn_yoy:.1%})")

    # Dividend
    if data.dividend_history and len(data.dividend_history) > 4:
        strengths.append("Consistent dividend payment history")

    # CF quality
    cf_ratio = fundamental.get("cf_vs_net_income")
    if cf_ratio is not None:
        if cf_ratio < 0.5:
            risks.append("Operating cash flow significantly below net income (low earnings quality)")
        elif cf_ratio > 1.2:
            strengths.append("Operating cash flow exceeds net income (high earnings quality)")

    logger.info(f"Risk analysis for {data.ticker}: {len(risks)} risks, {len(strengths)} strengths")
    return risks, strengths
