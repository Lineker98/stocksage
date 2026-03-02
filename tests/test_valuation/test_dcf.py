"""Tests for DCF valuation."""

from __future__ import annotations

import pytest

from stocksage.config.models import ValuationMethod
from stocksage.valuation import dcf


@pytest.mark.asyncio
async def test_dcf_basic(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions):
    result = await dcf.run(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions)
    assert result is not None
    assert result.method == ValuationMethod.DCF
    assert result.intrinsic_value > 0
    assert result.current_price == 35.50
    assert result.margin_of_safety_price < result.intrinsic_value
    assert result.margin_of_safety_price == pytest.approx(
        result.intrinsic_value * 0.75, abs=0.02
    )


@pytest.mark.asyncio
async def test_dcf_known_values(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions):
    """Test DCF with known inputs to verify calculation."""
    result = await dcf.run(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions)
    assert result is not None

    # Verify FCF projections grow at growth rate
    details = result.details
    base_fcf = details["base_fcf"]
    assert base_fcf == 20_000_000

    projected = details["projected_fcfs"]
    assert len(projected) == 5
    assert projected[0] == pytest.approx(base_fcf * 1.05, rel=0.01)

    # Enterprise value should be positive
    assert details["enterprise_value"] > 0

    # Upside calculation
    expected_upside = (result.intrinsic_value - 35.50) / 35.50
    assert result.upside_pct == pytest.approx(expected_upside, abs=0.01)


@pytest.mark.asyncio
async def test_dcf_no_fcf(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions):
    """DCF should return None when no FCF."""
    sample_analysis.fundamental["fcf"] = None
    result = await dcf.run(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions)
    assert result is None


@pytest.mark.asyncio
async def test_dcf_no_shares(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions):
    """DCF should return None when no shares outstanding."""
    sample_analysis.fundamental["shares_outstanding"] = None
    sample_financial_data.shares_outstanding = None
    result = await dcf.run(sample_financial_data, sample_analysis, sample_macro, dcf_assumptions)
    assert result is None
