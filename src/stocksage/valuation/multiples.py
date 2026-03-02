"""Relative valuation using multiples (P/E, EV/EBITDA, P/B)."""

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


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    s = sorted(values)
    n = len(s)
    if n % 2 == 0:
        return (s[n // 2 - 1] + s[n // 2]) / 2
    return s[n // 2]


async def run(
    data: FinancialData,
    analysis: AnalysisResult,
    macro: MacroData,
    assumptions: ValuationAssumptions,
) -> ValuationResult | None:
    """Relative valuation based on peer multiples."""
    fund = analysis.fundamental
    sector = analysis.sector_comparison
    current_price = data.current_price
    eps = fund.get("eps")
    bvps = fund.get("bvps")

    if not current_price:
        return None

    peers = sector.get("peers", [])
    peer_data = [p for p in peers if p.get("ticker") != data.ticker]

    valuations: dict[str, Any] = {}

    # P/E based
    if eps and eps > 0:
        peer_pes = [p["pe_ratio"] for p in peer_data if p.get("pe_ratio") and p["pe_ratio"] > 0]
        median_pe = _median(peer_pes) if peer_pes else assumptions.custom_params.get("target_pe")
        if median_pe:
            pe_value = eps * median_pe
            valuations["pe_value"] = pe_value
            valuations["peer_median_pe"] = median_pe

    # P/B based
    if bvps and bvps > 0:
        peer_pbs = [p["price_to_book"] for p in peer_data if p.get("price_to_book") and p["price_to_book"] > 0]
        median_pb = _median(peer_pbs) if peer_pbs else None
        if median_pb:
            pb_value = bvps * median_pb
            valuations["pb_value"] = pb_value
            valuations["peer_median_pb"] = median_pb

    # EV/EBITDA based
    ev_ebitda_company = data.extra_info.get("enterpriseToEbitda")
    peer_ev_ebitdas = [p["ev_ebitda"] for p in peer_data if p.get("ev_ebitda") and p["ev_ebitda"] > 0]
    median_ev_ebitda = _median(peer_ev_ebitdas) if peer_ev_ebitdas else None

    if median_ev_ebitda and ev_ebitda_company and ev_ebitda_company > 0:
        implied_adjustment = median_ev_ebitda / ev_ebitda_company
        ev_ebitda_value = current_price * implied_adjustment
        valuations["ev_ebitda_value"] = ev_ebitda_value
        valuations["peer_median_ev_ebitda"] = median_ev_ebitda

    if not valuations:
        return None

    # Blend available valuations
    values = [v for k, v in valuations.items() if k.endswith("_value") and v is not None and v > 0]
    if not values:
        return None

    intrinsic_value = sum(values) / len(values)
    upside = (intrinsic_value - current_price) / current_price
    mos_price = intrinsic_value * (1 - assumptions.margin_of_safety)

    return ValuationResult(
        method=ValuationMethod.MULTIPLES,
        intrinsic_value=round(intrinsic_value, 2),
        current_price=current_price,
        upside_pct=round(upside, 4),
        margin_of_safety_price=round(mos_price, 2),
        assumptions=assumptions,
        details=valuations,
    )
