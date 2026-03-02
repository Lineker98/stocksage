"""Custom valuation using user-defined expression."""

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

ALLOWED_NAMES = {
    "abs": abs,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "log": math.log,
    "pow": pow,
}


async def run(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
    assumptions: ValuationAssumptions,
) -> ValuationResult | None:
    """Evaluate a custom valuation expression."""
    expression = assumptions.custom_params.get("expression", "")
    if not expression:
        return None

    current_price = data.current_price
    if not current_price:
        return None

    fund = analysis.fundamental

    # Build available variables
    variables = {
        "revenue": fund.get("revenue") or 0,
        "net_income": fund.get("net_income") or 0,
        "fcf": fund.get("fcf") or 0,
        "eps": fund.get("eps") or 0,
        "bvps": fund.get("bvps") or 0,
        "dps": fund.get("dps") or 0,
        "roe": fund.get("roe") or 0,
        "shares": fund.get("shares_outstanding") or data.shares_outstanding or 1,
        "price": current_price,
        "market_cap": data.market_cap or 0,
        "debt": fund.get("long_term_debt") or 0,
        "equity": fund.get("equity") or 0,
        "assets": fund.get("total_assets") or 0,
        "growth": assumptions.growth_rate,
        "discount": assumptions.discount_rate,
        **ALLOWED_NAMES,
    }

    try:
        # Restricted eval - only allowed names and variables
        intrinsic_value = float(eval(expression, {"__builtins__": {}}, variables))  # noqa: S307
    except Exception as e:
        return None

    if intrinsic_value <= 0:
        return None

    upside = (intrinsic_value - current_price) / current_price
    mos_price = intrinsic_value * (1 - assumptions.margin_of_safety)

    return ValuationResult(
        method=ValuationMethod.CUSTOM,
        intrinsic_value=round(intrinsic_value, 2),
        current_price=current_price,
        upside_pct=round(upside, 4),
        margin_of_safety_price=round(mos_price, 2),
        assumptions=assumptions,
        details={
            "expression": expression,
            "variables_used": {k: v for k, v in variables.items() if k not in ALLOWED_NAMES},
        },
    )
