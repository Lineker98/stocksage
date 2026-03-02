"""Discounted Cash Flow (DCF) valuation."""

from __future__ import annotations

from typing import Any

from stocksage.config.models import (
    AnalysisResult,
    FinancialData,
    MacroData,
    ValuationAssumptions,
    ValuationMethod,
    ValuationResult,
)


async def run(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
    assumptions: ValuationAssumptions,
) -> ValuationResult | None:
    """Two-stage DCF valuation."""
    fund = analysis.fundamental
    fcf = fund.get("fcf")
    shares = fund.get("shares_outstanding") or data.shares_outstanding
    current_price = data.current_price

    if not fcf or not shares or shares <= 0 or not current_price:
        return None

    discount_rate = assumptions.discount_rate
    growth_rate = assumptions.growth_rate
    terminal_growth = assumptions.terminal_growth_rate
    years = assumptions.projection_years

    # Project FCFs
    projected_fcfs = []
    current_fcf = fcf
    for year in range(1, years + 1):
        current_fcf *= (1 + growth_rate)
        projected_fcfs.append(current_fcf)

    # Terminal value
    terminal_fcf = projected_fcfs[-1] * (1 + terminal_growth)
    terminal_value = terminal_fcf / (discount_rate - terminal_growth)

    # Discount to present
    pv_fcfs = []
    for i, cf in enumerate(projected_fcfs):
        pv = cf / (1 + discount_rate) ** (i + 1)
        pv_fcfs.append(pv)

    pv_terminal = terminal_value / (1 + discount_rate) ** years

    enterprise_value = sum(pv_fcfs) + pv_terminal

    # Subtract net debt
    long_term_debt = fund.get("long_term_debt") or 0
    equity_value = enterprise_value - long_term_debt

    intrinsic_value = equity_value / shares

    if intrinsic_value <= 0:
        return None

    upside = (intrinsic_value - current_price) / current_price
    mos_price = intrinsic_value * (1 - assumptions.margin_of_safety)

    return ValuationResult(
        method=ValuationMethod.DCF,
        intrinsic_value=round(intrinsic_value, 2),
        current_price=current_price,
        upside_pct=round(upside, 4),
        margin_of_safety_price=round(mos_price, 2),
        assumptions=assumptions,
        details={
            "base_fcf": fcf,
            "projected_fcfs": [round(f, 2) for f in projected_fcfs],
            "pv_fcfs": [round(f, 2) for f in pv_fcfs],
            "terminal_value": round(terminal_value, 2),
            "pv_terminal": round(pv_terminal, 2),
            "enterprise_value": round(enterprise_value, 2),
            "equity_value": round(equity_value, 2),
            "net_debt": long_term_debt,
        },
    )
