"""Tests for Graham valuation."""

from __future__ import annotations

import math

import pytest

from stocksage.config.models import ValuationMethod
from stocksage.valuation import graham


@pytest.mark.asyncio
async def test_graham_number(sample_financial_data, sample_analysis, sample_macro, graham_assumptions):
    result = await graham.run(sample_financial_data, sample_analysis, sample_macro, graham_assumptions)
    assert result is not None
    assert result.method == ValuationMethod.GRAHAM

    # Verify Graham Number: sqrt(22.5 * EPS * BVPS)
    eps = sample_analysis.fundamental["eps"]
    bvps = sample_analysis.fundamental["bvps"]
    expected_gn = math.sqrt(22.5 * eps * bvps)
    assert result.details["graham_number"] == pytest.approx(expected_gn, rel=0.01)


@pytest.mark.asyncio
async def test_graham_modified(sample_financial_data, sample_analysis, sample_macro, graham_assumptions):
    result = await graham.run(sample_financial_data, sample_analysis, sample_macro, graham_assumptions)
    assert result is not None

    # Should have modified_graham in details
    assert "modified_graham" in result.details
    assert result.details["modified_graham"] > 0


@pytest.mark.asyncio
async def test_graham_no_eps(sample_financial_data, sample_analysis, sample_macro, graham_assumptions):
    sample_analysis.fundamental["eps"] = None
    result = await graham.run(sample_financial_data, sample_analysis, sample_macro, graham_assumptions)
    assert result is None


@pytest.mark.asyncio
async def test_graham_negative_eps(sample_financial_data, sample_analysis, sample_macro, graham_assumptions):
    sample_analysis.fundamental["eps"] = -1.0
    sample_analysis.fundamental["bvps"] = 10.0
    result = await graham.run(sample_financial_data, sample_analysis, sample_macro, graham_assumptions)
    # Should return None since negative EPS can't produce valid Graham Number
    assert result is None


@pytest.mark.asyncio
async def test_graham_margin_of_safety(sample_financial_data, sample_analysis, sample_macro, graham_assumptions):
    result = await graham.run(sample_financial_data, sample_analysis, sample_macro, graham_assumptions)
    assert result is not None
    assert result.margin_of_safety_price == pytest.approx(
        result.intrinsic_value * 0.75, abs=0.02
    )
