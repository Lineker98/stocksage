"""Macroeconomic impact analysis."""

from __future__ import annotations

from typing import Any

from loguru import logger

from stocksage.config.models import FinancialData, MacroData


def analyze_macro_impact(
    data: FinancialData,
    fundamental: dict[str, Any],
    macro: MacroData,
) -> dict[str, Any]:
    """Analyze how macro conditions affect the stock."""
    results: dict[str, Any] = {}

    # Interest rate sensitivity (based on leverage)
    debt_to_equity = fundamental.get("debt_to_equity")
    if debt_to_equity is not None:
        if debt_to_equity > 1.5:
            results["interest_rate_sensitivity"] = "HIGH"
            results["interest_rate_note"] = (
                "High leverage makes this company very sensitive to interest rate changes."
            )
        elif debt_to_equity > 0.5:
            results["interest_rate_sensitivity"] = "MODERATE"
            results["interest_rate_note"] = (
                "Moderate leverage; interest rate changes have meaningful but manageable impact."
            )
        else:
            results["interest_rate_sensitivity"] = "LOW"
            results["interest_rate_note"] = (
                "Low leverage provides insulation from interest rate changes."
            )
    else:
        results["interest_rate_sensitivity"] = "UNKNOWN"

    # Current rate environment
    if data.market.value == "BR" and macro.selic_rate is not None:
        results["reference_rate"] = macro.selic_rate
        results["reference_rate_name"] = "Selic"
    elif macro.fed_funds_rate is not None:
        results["reference_rate"] = macro.fed_funds_rate
        results["reference_rate_name"] = "Fed Funds"

    # Inflation exposure (margin stability)
    net_margin = fundamental.get("net_margin")
    if net_margin is not None:
        if net_margin < 0.05:
            results["inflation_exposure"] = "HIGH"
            results["inflation_note"] = "Thin margins leave little buffer against cost inflation."
        elif net_margin < 0.15:
            results["inflation_exposure"] = "MODERATE"
            results["inflation_note"] = "Moderate margins may compress under persistent inflation."
        else:
            results["inflation_exposure"] = "LOW"
            results["inflation_note"] = "Strong margins provide good pricing power against inflation."
    else:
        results["inflation_exposure"] = "UNKNOWN"

    # CPI data
    if macro.cpi_yoy is not None:
        results["cpi_yoy"] = macro.cpi_yoy
    if macro.ipca_yoy is not None:
        results["ipca_yoy"] = macro.ipca_yoy

    # Currency exposure
    if data.market.value == "BR":
        results["currency_exposure"] = "USD/BRL"
        sector = data.sector.lower()
        if sector in ("energy", "materials", "mining"):
            results["currency_note"] = (
                "Commodity exporter: benefits from BRL depreciation (USD-denominated revenues)."
            )
        else:
            results["currency_note"] = (
                "Domestic-focused: BRL depreciation may increase input costs."
            )
    else:
        results["currency_exposure"] = "USD"
        results["currency_note"] = "USD-based company; monitor DXY and trade policy impacts."

    # GDP growth context
    if macro.gdp_growth is not None:
        results["gdp_growth"] = macro.gdp_growth
        if macro.gdp_growth > 2.5:
            results["economic_cycle"] = "EXPANSION"
        elif macro.gdp_growth > 0:
            results["economic_cycle"] = "MODERATE_GROWTH"
        elif macro.gdp_growth > -1:
            results["economic_cycle"] = "STAGNATION"
        else:
            results["economic_cycle"] = "RECESSION"

    # Unemployment
    if macro.unemployment_rate is not None:
        results["unemployment_rate"] = macro.unemployment_rate

    # Equity risk premium context
    results["equity_risk_premium"] = macro.equity_risk_premium
    results["risk_free_rate"] = macro.risk_free_rate

    logger.info(f"Macro impact analysis complete for {data.ticker}")
    return results
