"""Dividend Discount Model (DDM) valuation."""

from __future__ import annotations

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
    """Gordon Growth Model / DDM valuation."""
    fund = analysis.fundamental
    dps = fund.get("dps")
    current_price = data.current_price

    if not dps or dps <= 0 or not current_price:
        return None

    discount_rate = assumptions.discount_rate
    growth_rate = assumptions.growth_rate

    if discount_rate <= growth_rate:
        return None

    # Gordon Growth Model: V = DPS * (1 + g) / (r - g)
    next_dividend = dps * (1 + growth_rate)
    intrinsic_value = next_dividend / (discount_rate - growth_rate)

    if intrinsic_value <= 0:
        return None

    upside = (intrinsic_value - current_price) / current_price
    mos_price = intrinsic_value * (1 - assumptions.margin_of_safety)

    return ValuationResult(
        method=ValuationMethod.DDM,
        intrinsic_value=round(intrinsic_value, 2),
        current_price=current_price,
        upside_pct=round(upside, 4),
        margin_of_safety_price=round(mos_price, 2),
        assumptions=assumptions,
        details={
            "current_dps": dps,
            "next_dividend": round(next_dividend, 4),
            "dividend_yield": round(dps / current_price, 4) if current_price else None,
        },
    )
