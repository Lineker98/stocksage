"""Graham valuation methods."""

from __future__ import annotations

import math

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
    """Graham Number and Modified Graham Formula."""
    fund = analysis.fundamental
    eps = fund.get("eps")
    bvps = fund.get("bvps")
    current_price = data.current_price

    if not current_price:
        return None

    details = {}
    values = []

    # Graham Number: sqrt(22.5 * EPS * BVPS)
    if eps and eps > 0 and bvps and bvps > 0:
        graham_number = math.sqrt(22.5 * eps * bvps)
        details["graham_number"] = round(graham_number, 2)
        values.append(graham_number)

    # Modified Graham: V = EPS * (8.5 + 2g) * 4.4 / Y
    # g = growth rate (%), Y = AAA corporate bond yield (use risk-free + spread)
    if eps and eps > 0:
        g = assumptions.growth_rate * 100  # convert to percentage
        y = (macro.risk_free_rate or 0.045) * 100  # convert to percentage
        if y > 0:
            modified = eps * (8.5 + 2 * g) * 4.4 / y
            if modified > 0:
                details["modified_graham"] = round(modified, 2)
                details["growth_rate_pct"] = g
                details["bond_yield_pct"] = y
                values.append(modified)

    if not values:
        return None

    intrinsic_value = sum(values) / len(values)
    upside = (intrinsic_value - current_price) / current_price
    mos_price = intrinsic_value * (1 - assumptions.margin_of_safety)

    return ValuationResult(
        method=ValuationMethod.GRAHAM,
        intrinsic_value=round(intrinsic_value, 2),
        current_price=current_price,
        upside_pct=round(upside, 4),
        margin_of_safety_price=round(mos_price, 2),
        assumptions=assumptions,
        details=details,
    )
